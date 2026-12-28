from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

CURRENCY_SYMBOLS = {"USD": "$", "CNY": "¥"}


def update_today(
    state: dict[str, Any] | None,
    currency: str,
    balance: Decimal,
    now: datetime,
) -> tuple[Decimal, dict[str, Any]]:
    today = now.date().isoformat()
    if state and state.get("date") == today and state.get("currency") == currency:
        last = Decimal(str(state.get("last_balance", balance)))
        spent = Decimal(str(state.get("spent_today", "0")))
        if balance < last:
            spent += last - balance
    else:
        spent = Decimal("0")

    return spent, {
        "date": today,
        "currency": currency,
        "last_balance": str(balance),
        "spent_today": str(spent),
    }


def format_money(amount: Decimal, currency: str) -> str:
    symbol = CURRENCY_SYMBOLS.get(currency, f"{currency} ")
    text = f"{amount:,.6f}"
    whole, _, fraction = text.partition(".")
    fraction = fraction.rstrip("0").ljust(2, "0")
    return f"{symbol}{whole}.{fraction}"
