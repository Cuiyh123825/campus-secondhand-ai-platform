from tests.support import (
    FakeDB,
    FakeLLM,
    FakeSensitive,
    client_for,
    make_services,
    stub_services,
)
from app.llm import LLMError
from app.guide import NO_RESULT_MESSAGE, FALLBACK_MESSAGE


COPYWRITING_BODY = {
    "name": "自行车",
    "condition": "LIKE_NEW",
    "purchasePrice": 800,
    "categoryId": 1,
    "keywords": "通勤",
}


def test_api_copywriting_with_stub() -> None:
    services, _, _ = stub_services("normal")
    with client_for(services) as client:
        response = client.post("/api/ai/copywriting", json=COPYWRITING_BODY)
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["title"] == "九成新 自行车"
    assert body["data"]["degraded"] is False
    assert body["data"]["suggestedPriceMin"] < body["data"]["suggestedPriceMax"]


def test_api_copywriting_invalid_json_falls_back() -> None:
    services, _, _ = stub_services("bad_json")
    with client_for(services) as client:
        response = client.post("/api/ai/copywriting", json=COPYWRITING_BODY)
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["degraded"] is True
    assert body["data"]["title"].startswith("九成新 自行车")


def test_api_copywriting_upstream_error_falls_back() -> None:
    services, _, _ = stub_services("error")
    with client_for(services) as client:
        response = client.post("/api/ai/copywriting", json=COPYWRITING_BODY)
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["degraded"] is True


def test_api_copywriting_validation_error_envelope() -> None:
    with client_for(make_services()) as client:
        response = client.post(
            "/api/ai/copywriting",
            json={**COPYWRITING_BODY, "name": ""},
        )
    assert response.status_code == 400
    assert response.json()["code"] == 40000


def test_api_copywriting_sensitive_input() -> None:
    services = make_services(sensitive=FakeSensitive(["代考"]))
    with client_for(services) as client:
        response = client.post(
            "/api/ai/copywriting",
            json={**COPYWRITING_BODY, "name": "代考资料"},
        )
    assert response.status_code == 400
    assert response.json()["code"] == 40001


def test_api_guide_stream_with_stub() -> None:
    services, _, ctx = stub_services("normal")
    with client_for(services) as client:
        response = client.post(
            "/api/ai/guide",
            json={"question": "九成新自行车", "stream": True},
        )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    text = response.text
    assert "event: meta" in text
    assert "event: delta" in text
    assert '"finishReason":"stop"' in text
    assert "product" not in text or "products" in text
    assert ctx.appended
    assert "根据在售商品" in ctx.appended[0][2]


def test_api_guide_non_stream_with_stub() -> None:
    services, _, _ = stub_services("normal")
    with client_for(services) as client:
        response = client.post(
            "/api/ai/guide",
            json={"question": "九成新自行车", "stream": False},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["degraded"] is False
    assert body["data"]["products"][0]["title"] == "九成新通勤自行车"
    assert "根据在售商品" in body["data"]["answer"]


def test_api_guide_no_result_stream() -> None:
    services = make_services(db=FakeDB(products=[]))
    with client_for(services) as client:
        response = client.post(
            "/api/ai/guide",
            json={"question": "九成新自行车", "stream": True},
        )
    text = response.text
    assert "event: meta" in text
    assert '"degraded":true' in text
    assert NO_RESULT_MESSAGE in text


def test_api_guide_stream_fallback_on_model_error() -> None:
    services = make_services(llm=FakeLLM(stream_error=LLMError("down")))
    with client_for(services) as client:
        response = client.post(
            "/api/ai/guide",
            json={"question": "九成新自行车", "stream": True},
        )
    text = response.text
    assert "event: fallback" in text
    assert FALLBACK_MESSAGE in text
    assert '"finishReason":"fallback"' in text


def test_api_guide_stream_disconnect_after_delta() -> None:
    services, _, _ = stub_services("disconnect")
    with client_for(services) as client:
        response = client.post(
            "/api/ai/guide",
            json={"question": "九成新自行车", "stream": True},
        )
    text = response.text
    assert "event: delta" in text
    assert "event: error" in text
    assert '"finishReason":"error"' in text


def test_api_guide_sensitive_input() -> None:
    services = make_services(sensitive=FakeSensitive(["代考"]))
    with client_for(services) as client:
        response = client.post(
            "/api/ai/guide",
            json={"question": "代考", "stream": True},
        )
    assert response.status_code == 400
    assert response.json()["code"] == 40001
