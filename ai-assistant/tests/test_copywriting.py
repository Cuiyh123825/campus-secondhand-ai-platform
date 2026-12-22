import asyncio
import json
from decimal import Decimal

import pytest

from app.conditions import CONDITION_LABELS
from app.copywriting import CopywritingService, resolve_price_reference
from app.errors import ApiError
from app.schemas import CopywritingRequest
from tests.support import FakeDB, FakeLLM, FakeSensitive, make_settings


def run(coro):
    return asyncio.run(coro)


def request(**overrides) -> CopywritingRequest:
    values = {
        "name": "自行车",
        "condition": "LIKE_NEW",
        "purchase_price": Decimal("800"),
        "category_id": 1,
        "keywords": "通勤",
    }
    values.update(overrides)
    return CopywritingRequest(**values)


def test_price_reference_uses_quartiles_with_enough_samples() -> None:
    reference = run(
        resolve_price_reference(
            FakeDB(price_values=[Decimal("100"), Decimal("200"), Decimal("300"), Decimal("400")]),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=Decimal("800"),
        )
    )
    assert reference.degraded is False
    assert reference.source == "同分类同成色"
    assert reference.sample_count == 4
    assert reference.min_price < reference.max_price


def test_condition_labels_use_market_database_wording() -> None:
    assert CONDITION_LABELS == {
        "NEW": "全新",
        "LIKE_NEW": "九成新",
        "GOOD": "七成新",
        "FAIR": "五成新及以下",
    }
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(chat_results=["不是 JSON", "还是不是 JSON"]),
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    result = run(service.generate(request(condition="GOOD")))
    assert result.title.startswith("七成新 自行车")
    assert "八成新" not in result.title


def test_price_reference_falls_back_to_condition_factor() -> None:
    reference = run(
        resolve_price_reference(
            FakeDB(price_values=[]),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=Decimal("1000"),
        )
    )
    assert reference.degraded is True
    assert reference.min_price == Decimal("700.00")
    assert reference.max_price == Decimal("850.00")


def test_copywriting_success_and_model_price_clamped() -> None:
    model_output = json.dumps(
        {
            "title": "九成新自行车",
            "description": "功能正常，支持校内面交。",
            "suggestedPriceMin": 1,
            "suggestedPriceMax": 99999,
        },
        ensure_ascii=False,
    )
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(chat_results=[model_output]),
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    result = run(service.generate(request()))
    assert result.title == "九成新自行车"
    assert result.degraded is False
    assert 0 < result.suggested_price_min < result.suggested_price_max


def test_copywriting_retries_once_after_bad_json() -> None:
    good = json.dumps(
        {
            "title": "自行车",
            "description": "成色良好。",
            "suggestedPriceMin": 500,
            "suggestedPriceMax": 600,
        },
        ensure_ascii=False,
    )
    llm = FakeLLM(chat_results=["不是 JSON", good])
    service = CopywritingService(
        db=FakeDB(),
        llm=llm,
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    result = run(service.generate(request()))
    assert result.title == "自行车"
    assert result.degraded is False
    assert len(llm.chat_calls) == 2


def test_copywriting_falls_back_after_two_bad_outputs() -> None:
    llm = FakeLLM(chat_results=["不是 JSON", "还是不是 JSON"])
    service = CopywritingService(
        db=FakeDB(),
        llm=llm,
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    result = run(service.generate(request()))
    assert result.degraded is True
    assert result.title.startswith("九成新 自行车")
    assert len(llm.chat_calls) == 2


def test_copywriting_rejects_sensitive_input() -> None:
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(),
        sensitive=FakeSensitive(["代考"]),
        settings=make_settings(),
    )
    with pytest.raises(ApiError) as exc_info:
        run(service.generate(request(name="代考资料")))
    assert exc_info.value.code == 40001
    assert exc_info.value.http_status == 400


def test_copywriting_rejects_unknown_category() -> None:
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(),
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    with pytest.raises(ApiError) as exc_info:
        run(service.generate(request(category_id=99)))
    assert exc_info.value.code == 40000


def test_copywriting_replaces_sensitive_model_output() -> None:
    model_output = json.dumps(
        {
            "title": "代考资料",
            "description": "提供代考服务",
            "suggestedPriceMin": 500,
            "suggestedPriceMax": 600,
        },
        ensure_ascii=False,
    )
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(chat_results=[model_output]),
        sensitive=FakeSensitive(["代考"]),
        settings=make_settings(),
    )
    result = run(service.generate(request()))
    assert "代考" not in result.title
    assert "代考" not in result.description
    assert "***" in result.title


def test_copywriting_rejects_model_output_with_off_platform_contact() -> None:
    model_output = json.dumps(
        {
            "title": "九成新自行车",
            "description": "详情见 https://example.com 或加我微信 abcdef123。",
        },
        ensure_ascii=False,
    )
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(chat_results=[model_output]),
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    result = run(service.generate(request()))
    assert result.degraded is True
    assert "http" not in result.description
    assert "微信" not in result.description
    assert result.title.startswith("九成新 自行车")


def test_copywriting_rejects_model_output_with_currency_amount() -> None:
    model_output = json.dumps(
        {
            "title": "九成新自行车",
            "description": "参考价 500 元，支持校内面交。",
        },
        ensure_ascii=False,
    )
    service = CopywritingService(
        db=FakeDB(),
        llm=FakeLLM(chat_results=[model_output]),
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    result = run(service.generate(request()))
    assert result.degraded is True
    assert "参考价 500 元" not in result.description
