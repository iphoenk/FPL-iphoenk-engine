from __future__ import annotations

import requests

from src.runtime_v6.http_client import AcquisitionClient


def _response(url: str, status: int, body: str = "") -> requests.Response:
    result = requests.Response()
    result.status_code = status
    result.url = url
    result.encoding = "utf-8"
    result.headers["Content-Type"] = "text/plain"
    result._content = body.encode("utf-8")
    result._content_consumed = True
    return result


class _CountingSession:
    def __init__(self, response: requests.Response):
        self.response = response
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        return self.response

    def post(self, *args, **kwargs):
        self.calls += 1
        return self.response


def test_circuit_opens_after_threshold_consecutive_access_restricted(monkeypatch) -> None:
    url = "https://example.invalid/understat-players"
    session = _CountingSession(_response(url, 405))
    monkeypatch.setattr(AcquisitionClient, "_session", lambda self: session)

    client = AcquisitionClient({"retry_attempts": 1, "circuit_breaker_failure_threshold": 2})
    source = {"id": "understat", "critical": False}
    request_cfg = {"id": "players_api", "url": url, "method": "POST", "expect": "json"}

    first = client.fetch(source, request_cfg, previous=None)
    assert first["validation_classification"] == "ENDPOINT_CONTRACT_CHANGED"
    assert first["circuit_consecutive_failures"] == 1
    assert session.calls == 1

    second = client.fetch(source, request_cfg, previous=first)
    assert second["validation_classification"] == "ENDPOINT_CONTRACT_CHANGED"
    assert second["circuit_consecutive_failures"] == 2
    assert session.calls == 2

    # Threshold reached: the third call must NOT hit the network at all.
    third = client.fetch(source, request_cfg, previous=second)
    assert third["status"] == "CIRCUIT_OPEN"
    assert third["validation_classification"] == "CIRCUIT_OPEN_PROVIDER_DEGRADED"
    assert third["circuit_opened"] is True
    assert session.calls == 2, "circuit breaker must short-circuit without a network call"


def test_circuit_never_fabricates_green_while_open(monkeypatch) -> None:
    url = "https://example.invalid/fotmob-api"
    session = _CountingSession(_response(url, 401))
    monkeypatch.setattr(AcquisitionClient, "_session", lambda self: session)

    client = AcquisitionClient({"retry_attempts": 1, "circuit_breaker_failure_threshold": 1})
    source = {"id": "fotmob", "critical": False}
    request_cfg = {"id": "league", "url": url, "expect": "json"}

    first = client.fetch(source, request_cfg, previous=None)
    assert first["validation_classification"] == "ACCESS_RESTRICTED_BY_PROVIDER"

    second = client.fetch(source, request_cfg, previous=first)
    assert second["status"] == "CIRCUIT_OPEN"
    assert second["health"] in {"AMBER", "RED"}
    assert second["health"] != "GREEN"


def test_circuit_resets_on_success(monkeypatch) -> None:
    url = "https://example.invalid/recovering"
    session = _CountingSession(_response(url, 401))
    monkeypatch.setattr(AcquisitionClient, "_session", lambda self: session)

    client = AcquisitionClient({"retry_attempts": 1, "circuit_breaker_failure_threshold": 5})
    source = {"id": "some_source", "critical": False}
    request_cfg = {"id": "req", "url": url, "expect": "json"}

    failing = client.fetch(source, request_cfg, previous=None)
    assert failing["circuit_consecutive_failures"] == 1

    session.response = _response(url, 200, "{}")
    recovered = client.fetch(source, request_cfg, previous=failing)
    assert recovered["circuit_consecutive_failures"] == 0
    assert recovered["circuit_classification"] is None


def test_transient_5xx_does_not_advance_circuit_breaker(monkeypatch) -> None:
    # A transient 5xx is already handled by the existing retry-within-attempt
    # logic and is not a durable provider rejection; it must not count
    # towards the circuit breaker threshold.
    url = "https://example.invalid/flaky"
    session = _CountingSession(_response(url, 503))
    monkeypatch.setattr(AcquisitionClient, "_session", lambda self: session)

    client = AcquisitionClient({"retry_attempts": 1, "circuit_breaker_failure_threshold": 2})
    source = {"id": "some_source", "critical": False}
    request_cfg = {"id": "req", "url": url, "expect": "json"}

    result = client.fetch(source, request_cfg, previous=None)
    assert result["validation_classification"] == "TRANSPORT_FAILURE"
    assert result["circuit_consecutive_failures"] == 0
