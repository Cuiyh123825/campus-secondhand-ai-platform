import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from app.errors import ApiError
from app.guide import (
    FALLBACK_MESSAGE,
    HEARTBEAT,
    NO_RESULT_MESSAGE,
    RELAXED_KEYWORDS_MESSAGE,
    GuideService,
)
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


def test_follow_up_inherits_budget_category_and_keywords() -> None:
    conversation_id = uuid4()
    ctx = FakeContext()
    ctx.store[(1, str(conversation_id))] = [
        {"role": "user", "content": "600元以内的自行车"},
        {"role": "assistant", "content": "有一辆九成新自行车。"},
    ]
    db = FakeDB()
    svc = service(db=db, context=ctx)
    plan = run(
        svc.prepare(
            GuideRequest(question="那九成新的呢", conversation_id=conversation_id),
            user_id=1,
        )
    )
    assert plan.products
    call = db.search_calls[0]
    assert call["category_id"] == 1
    assert call["max_price"] == Decimal("600.00")
    assert call["condition"] == "LIKE_NEW"
    assert "自行车" in call["keywords"]


def test_new_category_does_not_inherit_previous_keywords() -> None:
    conversation_id = uuid4()
    ctx = FakeContext()
    ctx.store[(1, str(conversation_id))] = [
        {"role": "user", "content": "600元以内的自行车"},
    ]
    db = FakeDB()
    svc = service(db=db, context=ctx)
    run(
        svc.prepare(
            GuideRequest(question="数码 九成新", conversation_id=conversation_id),
            user_id=1,
        )
    )
    call = db.search_calls[0]
    assert call["category_id"] == 2
    assert "自行车" not in call["keywords"]
    assert call["max_price"] == Decimal("600.00")


def test_keyword_relaxation_is_reported_non_stream() -> None:
    db = FakeDB()
    svc = service(db=db, llm=FakeLLM(chat_results=["推荐通勤自行车"]))
    plan = run(svc.prepare(GuideRequest(question="电动车"), user_id=1))
    assert plan.products
    assert plan.relaxed_keywords is True
    assert [call["keywords"] for call in db.search_calls] == [["电动车"], []]
    result = run(svc.non_stream(plan))
    assert result.answer.startswith(RELAXED_KEYWORDS_MESSAGE)
    assert "推荐通勤自行车" in result.answer


def test_keyword_relaxation_hint_is_streamed_successfully() -> None:
    svc = service(llm=FakeLLM(stream_chunks=["推荐", "自行车"]))
    plan = run(svc.prepare(GuideRequest(question="电动车"), user_id=1))
    assert plan.relaxed_keywords is True
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert RELAXED_KEYWORDS_MESSAGE in text
    assert '"finishReason":"stop"' in text
    assert svc._context.appended
    assert RELAXED_KEYWORDS_MESSAGE in svc._context.appended[0][2]


def test_keyword_relaxation_is_in_stream_fallback() -> None:
    svc = service(llm=FakeLLM(stream_error=LLMError("模型不可用")))
    plan = run(svc.prepare(GuideRequest(question="电动车"), user_id=1))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert RELAXED_KEYWORDS_MESSAGE in text
    assert '"finishReason":"fallback"' in text


def test_no_result_stream_does_not_call_model_and_writes_context() -> None:
    ctx = FakeContext()
    svc = service(db=FakeDB(products=[]), context=ctx)
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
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
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: meta" in text
    assert '"text":"推荐自行车"' in text
    assert '"finishReason":"stop"' in text
    assert len(svc._llm.stream_calls) == 1
    assert ctx.appended[0][2] == "推荐自行车"


def test_stream_falls_back_when_model_fails_before_first_delta() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_error=LLMError("模型不可用")),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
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
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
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
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
    events = run(collect(svc.stream_events(plan)))
    text = "".join(events)
    assert "event: delta" in text
    assert "event: error" in text
    assert '"finishReason":"error"' in text
    assert ctx.appended == []


def test_non_stream_success_writes_context() -> None:
    ctx = FakeContext()
    svc = service(llm=FakeLLM(chat_results=["推荐这辆自行车"]), context=ctx)
    plan = run(
        svc.prepare(
            GuideRequest(question="九成新自行车", stream=False),
            user_id=1,
        )
    )
    response = run(svc.non_stream(plan))
    assert response.answer == "推荐这辆自行车"
    assert response.degraded is False
    assert ctx.appended[0][2] == "推荐这辆自行车"


def test_non_stream_failure_falls_back_without_context() -> None:
    ctx = FakeContext()
    svc = service(llm=FakeLLM(chat_results=[LLMError("超时")]), context=ctx)
    plan = run(
        svc.prepare(
            GuideRequest(question="九成新自行车", stream=False),
            user_id=1,
        )
    )
    response = run(svc.non_stream(plan))
    assert response.answer == FALLBACK_MESSAGE
    assert response.degraded is True
    assert ctx.appended == []


def test_non_stream_falls_back_on_unexpected_model_error() -> None:
    ctx = FakeContext()
    svc = service(llm=FakeLLM(chat_results=[RuntimeError("unexpected")]), context=ctx)
    plan = run(
        svc.prepare(
            GuideRequest(question="九成新自行车", stream=False),
            user_id=1,
        )
    )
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
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
    events = run(collect(svc.stream_events(plan)))
    assert "event: delta" in "".join(events)
    assert "代考" not in "".join(events)
    assert "***" in "".join(events)
    assert "代考" not in ctx.appended[0][2]


def test_guide_rejects_sensitive_input() -> None:
    svc = service(sensitive=FakeSensitive(["代考"]))
    with pytest.raises(ApiError) as exc_info:
        run(svc.prepare(GuideRequest(question="代考"), user_id=1))
    assert exc_info.value.code == 40001


def test_guide_relaxes_keywords_when_no_rows() -> None:
    db = FakeDB()
    svc = service(db=db)
    plan = run(svc.prepare(GuideRequest(question="九成新山地车"), user_id=1))
    assert plan.products
    assert len(db.search_calls) == 2
    assert db.search_calls[0]["keywords"]
    assert db.search_calls[1]["keywords"] == []


def test_stream_sends_heartbeat_while_waiting_for_model() -> None:
    svc = service(
        llm=FakeLLM(
            stream_chunks=["第一句。", "第二句。"],
            first_token_delay=0.08,
            stream_delay=0.05,
        ),
        settings=make_settings(sse_heartbeat_seconds=0.02),
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
    text = "".join(run(collect(svc.stream_events(plan))))
    assert HEARTBEAT in text
    assert "event: delta" in text
    assert '"finishReason":"stop"' in text
    assert '"degraded":false' in text


def test_stream_rejects_unsafe_model_output_before_any_delta() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_chunks=["加我微信 abcdef123 下单"]),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
    text = "".join(run(collect(svc.stream_events(plan))))
    assert "event: delta" not in text
    assert "微信" not in text
    assert "event: fallback" in text
    assert '"finishReason":"fallback"' in text
    assert ctx.appended == []


def test_stream_rejects_unsafe_output_after_safe_delta() -> None:
    ctx = FakeContext()
    svc = service(
        llm=FakeLLM(stream_chunks=["第一句。", "加我微信 abcdef123 下单"]),
        context=ctx,
    )
    plan = run(svc.prepare(GuideRequest(question="九成新自行车"), user_id=1))
    text = "".join(run(collect(svc.stream_events(plan))))
    assert "event: delta" in text
    assert "微信" not in text
    assert "event: error" in text
    assert '"finishReason":"error"' in text
    assert ctx.appended == []


def test_guide_fact_context_contains_only_matching_candidates() -> None:
    svc = service()
    plan = run(
        svc.prepare(
            GuideRequest(question="600元以内的九成新自行车"),
            user_id=1,
        )
    )
    prompt = plan.messages[-1]["content"]
    assert "商品ID：1" in prompt
    assert "价格：520.00元" in prompt
    assert "成色：九成新" in prompt
    assert "青轴机械键盘" not in prompt


def test_guide_accepts_candidate_and_budget_prices_in_stream() -> None:
    svc = service(
        llm=FakeLLM(stream_chunks=["九成新自行车520元，符合600元预算。"]),
    )
    plan = run(
        svc.prepare(
            GuideRequest(question="600元以内的九成新自行车"),
            user_id=1,
        )
    )
    text = "".join(run(collect(svc.stream_events(plan))))
    assert "event: delta" in text
    assert "520元" in text
    assert "600元预算" in text
    assert '"finishReason":"stop"' in text
    assert '"degraded":false' in text


def test_guide_rejects_invented_price_non_stream() -> None:
    svc = service(
        llm=FakeLLM(chat_results=["这辆车只要400元。"]),
    )
    plan = run(
        svc.prepare(
            GuideRequest(question="600元以内的九成新自行车", stream=False),
            user_id=1,
        )
    )
    response = run(svc.non_stream(plan))
    assert response.answer == FALLBACK_MESSAGE
    assert response.degraded is True


def test_guide_rejects_invented_price_in_stream_before_delta() -> None:
    svc = service(llm=FakeLLM(stream_chunks=["这辆车只要400元。"]))
    plan = run(
        svc.prepare(
            GuideRequest(question="600元以内的九成新自行车"),
            user_id=1,
        )
    )
    text = "".join(run(collect(svc.stream_events(plan))))
    assert "event: delta" not in text
    assert "400元" not in text
    assert "event: fallback" in text
    assert '"finishReason":"fallback"' in text
