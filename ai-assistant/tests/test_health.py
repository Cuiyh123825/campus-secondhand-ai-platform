from tests.support import client_for, make_services


def test_health_returns_up() -> None:
    with client_for(make_services()) as client:
        response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "UP"
    assert body["data"]["service"] == "ai-assistant"
    assert body["data"]["model"] == "stub"
