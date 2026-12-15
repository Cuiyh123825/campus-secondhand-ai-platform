import asyncio

import pytest

from app.errors import ApiError
from app.guide import GuideService, NO_RESULT_MESSAGE, FALLBACK_MESSAGE
from app.llm import LLMError
from app.schemas import GuideRequest
from tests.support import FakeContext, FakeDB, FakeLLM, FakeSensitive, make_settings


def run(coro):
    return asyncio.run(coro)


async def collect(generator):
    return [event async for event in generator]


def service(**kwargs) -> GuideService:
    values = {
        "db": FakeDB(),
        "llm": FakeLLM(),
        "sensitive": FakeSensitive(),
        "context": FakeContext(),
        "settings": make_settings(),
    }
    values.update(kwargs)
    return GuideService(**values)


def test_no_result_stream_does_not_call_model_and_writes_context() -> None:
    ctx = FakeContext()
    svc = service(db=FakeDB(products=[]), context=ctx)
    plan = run(svc.prepare(GuideRequest(question="九成新自行车")))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: meta" in text
    assert '"degraded":true' in text
    assert NO_RESULT_MESSAGE in text
    assert '"finishReason":"stop"' in text
    assert svc._llm.stream_calls == []
    assert ctx.appended and ctx.appended[0][2] == NO_RESULT_MESSAGE


def test_stream_success_emits_deltas_and_writes_context() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_chunks=["推荐", "自行车"]),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车")))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: meta" in text
    assert '"text":"推荐"' in text
    assert '"text":"自行车"' in text
    assert '"finishReason":"stop"' in text
    assert len(svc._llm.stream_calls) == 1
    assert ctx.appended[0][2] == "推荐自行车"


def test_stream_falls_back_when_model_fails_before_first_delta() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_error=LLMError("模型不可用")),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车")))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: fallback" in text
    assert FALLBACK_MESSAGE in text
    assert '"finishReason":"fallback"' in text
    assert ctx.appended == []


def test_stream_falls_back_on_unexpected_model_error() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_error=RuntimeError("unexpected")),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车")))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: fallback" in text
    assert '"finishReason":"fallback"' in text
    assert ctx.appended == []


def test_stream_emits_error_when_model_fails_after_delta() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(
            stream_chunks=["这是一段很长的开头，已经足够展示给用户。"],
            stream_error=LLMError("中途断开"),
        ),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车")))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: delta" in text
    assert "event: error" in text
    assert '"finishReason":"error"' in text
    assert ctx.appended == []


def test_non_stream_success_writes_context() -> None:
    ctx = FakeContext()
    svc = service(llm=FakeLLM(chat_results=["推荐这辆自行车"]), context=ctx)
    plan = run(svc.prepare(GuideRequest(question="九成新自行车", stream=False)))
    response = run(svc.non_stream(plan))
    assert response.answer == "推荐这辆自行车"
    assert response.degraded is False
    assert ctx.appended[0][2] == "推荐这辆自行车"


def test_non_stream_failure_falls_back_without_context() -> None:
    ctx = FakeContext()
    svc = service(llm=FakeLLM(chat_results=[LLMError("超时")]), context=ctx)
    plan = run(svc.prepare(GuideRequest(question="九成新自行车", stream=False)))
    response = run(svc.non_stream(plan))
    assert response.answer == FALLBACK_MESSAGE
    assert response.degraded is True
    assert ctx.appended == []


def test_non_stream_falls_back_on_unexpected_model_error() -> None:
    ctx = FakeContext()
    svc = service(llm=FakeLLM(chat_results=[RuntimeError("unexpected")]), context=ctx)
    plan = run(svc.prepare(GuideRequest(question="九成新自行车", stream=False)))
    response = run(svc.non_stream(plan))
    assert response.answer == FALLBACK_MESSAGE
    assert response.degraded is True
    assert ctx.appended == []


def test_stream_filter_handles_sensitive_word_split_across_chunks() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_chunks=["请勿代", "考资料"]),
        sensitive=FakeSensitive(["代考"]),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车")))
    events = run(collect(svc.stream_events(plan)))
    assert "event: delta" in "".join(events)
    assert "代考" not in "".join(events)
    assert "***" in "".join(events)
    assert "代考" not in ctx.appended[0][2]


def test_guide_rejects_sensitive_input() -> None:
    svc = service(sensitive=FakeSensitive(["代考"]))
    with pytest.raises(ApiError) as exc_info:
        run(svc.prepare(GuideRequest(question="代考")))
    assert exc_info.value.code == 40001


def test_guide_relaxes_keywords_when_no_rows() -> None:
    db = FakeDB()
    svc = service(db=db)
    plan = run(svc.prepare(GuideRequest(question="九成新山地车")))
    assert plan.products
    assert len(db.search_calls) == 2
    assert db.search_calls[0]["keywords"]
    assert db.search_calls[1]["keywords"] == []
