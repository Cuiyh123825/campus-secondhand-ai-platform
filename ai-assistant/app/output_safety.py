"""Guardrails for model-generated text.

LLM output is only a draft: it may not redirect users to external channels,
request off-platform payment, or invent a price different from the numbers the
service already calculated.  The service either replaces such a draft with a
safe template answer or rejects it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_URL_RE = re.compile(
    r"(?:https?://|www\.|(?<![A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+"
    r"(?:com|cn|net|org|top|xyz|link|cc|io|me|vip|shop|site)(?![A-Za-z0-9-]))",
    re.IGNORECASE,
)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

_CONTACT_PATTERNS = (
    re.compile(r"(?:加|添加|联系|找|用)\s*(?:我\s*)?(?:微信|徽信|vx|wx|v信|qq|QQ|扣扣)", re.IGNORECASE),
    re.compile(r"(?:微信|徽信|vx|wx|v信|QQ|qq|扣扣)\s*(?:联系|私聊|私信|转账|支付|付款|收款)", re.IGNORECASE),
    re.compile(r"(?:微信|徽信|vx|wx|v信|QQ|qq|扣扣)\s*[:：]?\s*[A-Za-z0-9_-]{5,}", re.IGNORECASE),
    re.compile(r"(?:手机号|手机号码|联系电话|联系方式|电话号码|电话)\s*[:：]?\s*[0-9][0-9 -]{6,}"),
    re.compile(r"(?:电话|手机)\s*[:：]?\s*[0-9][0-9 -]{6,}"),
    re.compile(r"(?:私聊|私信|站外联系|线下联系)"),
    re.compile(r"联系方式|联系电话"),
    re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
)

_PAYMENT_PATTERNS = (
    re.compile(r"二维码|收款码|付款码|扫码|扫一扫"),
    re.compile(r"支付宝|微信支付|银行卡|红包|转账|汇款|花呗|信用卡"),
    re.compile(r"站外"),
    re.compile(r"私下\s*(?:交易|支付|付款|转账)"),
    re.compile(r"线下\s*(?:支付|付款|转账|交易)"),
    re.compile(r"直接\s*(?:转账|打款|付款|支付)"),
    re.compile(r"先\s*(?:付款|付钱|转账|打款)"),
)

_PRICE_PATTERNS = (
    re.compile(
        r"(?<!\d)(\d[\d,]*(?:\.\d{1,2})?)\s*(?:-|~|–|—|至|到)\s*"
        r"(\d[\d,]*(?:\.\d{1,2})?)\s*(?:元|块|人民币)"
    ),
    re.compile(r"(?:¥|￥|RMB|CNY)\s*(\d[\d,]*(?:\.\d{1,2})?)", re.IGNORECASE),
    re.compile(r"(?<!\d)(\d[\d,]*(?:\.\d{1,2})?)\s*(?:元|块|人民币)"),
    re.compile(
        r"(?:价格|售价|卖价|报价|建议价|参考价|仅售|原价|入手价|预算|低至|只要)"
        r"\s*(?:为|是|约|在|大约|大概|[:：])?\s*(?:¥|￥)?\s*(\d[\d,]*(?:\.\d{1,2})?)"
    ),
)


class OutputSafetyError(Exception):
    """Raised when a model draft must not reach the user unchanged."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _money(value: object) -> Decimal:
    if isinstance(value, Decimal):
        amount = value
    else:
        amount = Decimal(str(value))
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_safe_text(text: str, *, allowed_prices: Iterable[object] = ()) -> None:
    """Reject contact/payment content and invented price amounts.

    The caller supplies every price it is allowed to mention (for example the
    code-computed reference low/high and the seller's purchase price).  Any
    currency amount that is not in that set is treated as an invented number.
    """

    if _URL_RE.search(text):
        raise OutputSafetyError("url")
    if _EMAIL_RE.search(text):
        raise OutputSafetyError("email")
    for pattern in _CONTACT_PATTERNS:
        if pattern.search(text):
            raise OutputSafetyError("contact")
    for pattern in _PAYMENT_PATTERNS:
        if pattern.search(text):
            raise OutputSafetyError("off_platform_payment")

    allowed: set[Decimal] = set()
    for value in allowed_prices:
        if value is None:
            continue
        try:
            allowed.add(_money(value))
        except (InvalidOperation, ValueError, TypeError):
            continue

    for pattern in _PRICE_PATTERNS:
        for match in pattern.finditer(text):
            for raw_amount in match.groups():
                if raw_amount is None:
                    continue
                try:
                    amount = _money(Decimal(raw_amount.replace(",", "")))
                except (InvalidOperation, ValueError):
                    raise OutputSafetyError("invalid_price") from None
                if amount not in allowed:
                    raise OutputSafetyError(f"invented_price:{amount}")
