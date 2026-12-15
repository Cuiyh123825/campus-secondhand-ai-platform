from decimal import Decimal

from app.dfa import DfaFilter, StreamingFilter
from app.guide import parse_question

CATEGORIES = [
    {"id": 1, "name": "运动户外"},
    {"id": 2, "name": "数码"},
    {"id": 3, "name": "图书"},
]


def test_dfa_finds_overlapping_prefix_patterns() -> None:
    dfa = DfaFilter(["abx", "bc"])
    assert dfa.contains("abc") is True
    assert dfa.replace("abc") == "a***"


def test_streaming_filter_handles_split_sensitive_word() -> None:
    dfa = DfaFilter(["代考"])
    streaming = StreamingFilter(dfa)
    assert streaming.feed("请勿代") == "请勿"
    assert streaming.feed("考资料") == "***资"
    assert streaming.flush() == "料"


def test_parse_budget_condition_and_bicycle_category() -> None:
    parsed = parse_question("500以内九成新自行车", CATEGORIES)
    assert parsed.budget == Decimal("500")
    assert parsed.condition == "LIKE_NEW"
    assert parsed.category_id == 1
    assert "自行车" in parsed.keywords


def test_parse_range_uses_upper_bound() -> None:
    parsed = parse_question("预算500-800，九成新", CATEGORIES)
    assert parsed.budget == Decimal("800")
    assert parsed.condition == "LIKE_NEW"


def test_parse_chinese_alias_and_stop_words() -> None:
    parsed = parse_question("想买二手手机，预算1500以内", CATEGORIES)
    assert parsed.budget == Decimal("1500")
    assert parsed.category_id == 2
    assert parsed.keywords == ["手机"]


def test_parse_normalizes_full_width_digits() -> None:
    parsed = parse_question("５００元以内的全新书", CATEGORIES)
    assert parsed.budget == Decimal("500")
    assert parsed.condition == "NEW"
    assert parsed.category_id == 3
