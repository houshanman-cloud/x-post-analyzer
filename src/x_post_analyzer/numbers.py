from __future__ import annotations

import re
from typing import Any

_UNIT_MULTIPLIER = {
    "万": 10_000,
    "萬": 10_000,
    "w": 10_000,
    "W": 10_000,
    "亿": 100_000_000,
    "億": 100_000_000,
    "k": 1_000,
    "K": 1_000,
    "m": 1_000_000,
    "M": 1_000_000,
    "b": 1_000_000_000,
    "B": 1_000_000_000,
}

_NUMBER_RE = re.compile(
    r"^\s*([+-]?\d+(?:[.,]\d+)*)\s*([万萬亿億kKwWmMbB])?\s*$"
)


def parse_number(value: Any) -> int:
    """Parse a view/count field into an int.

    Accepts plain integers, comma-separated thousands, and Chinese/English
    units such as 1.2万, 3亿, 1.5k, 2.3M.
    """
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(round(value))

    text = str(value).strip()
    if not text or text in {".", "-", "+"}:
        return 0

    text = text.replace("，", ",").replace("+", "").replace("~", "")
    match = _NUMBER_RE.match(text)
    if match:
        raw, unit = match.group(1), match.group(2)
        # If a decimal point is present, remaining commas are thousands separators.
        # If only commas are present, treat them as thousands separators.
        if "." in raw:
            raw = raw.replace(",", "")
        elif raw.count(",") == 1 and len(raw.split(",")[1]) != 3:
            # A single comma with a non-3-digit tail is a decimal, e.g. 1,2万
            raw = raw.replace(",", ".")
        else:
            raw = raw.replace(",", "")
        number = float(raw)
        if unit:
            number *= _UNIT_MULTIPLIER[unit]
        return int(round(number))

    fallback = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if fallback:
        return int(round(float(fallback.group())))
    return 0


def format_number(value: float | int) -> str:
    """Format a count with thousands separators; drop trailing .0."""
    if isinstance(value, float) and not value.is_integer():
        return f"{value:,.1f}"
    return f"{int(round(value)):,}"
