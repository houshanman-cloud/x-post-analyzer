from __future__ import annotations

import csv
from pathlib import Path

from x_post_analyzer.models import Post
from x_post_analyzer.numbers import parse_number

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "account": (
        "账号",
        "帐户",
        "账户",
        "用户",
        "博主",
        "account",
        "author",
        "user",
        "handle",
        "username",
        "name",
    ),
    "text": (
        "原文全文",
        "原文",
        "内容",
        "正文",
        "全文",
        "text",
        "content",
        "post",
        "tweet",
        "body",
    ),
    "views": (
        "浏览",
        "浏览量",
        "展示",
        "展示量",
        "曝光",
        "views",
        "view",
        "impressions",
        "impression",
    ),
    "topic": ("题材", "主题", "分类", "话题", "topic", "category", "tag"),
    "stance": ("表态方式", "表态", "写法", "stance", "style", "tone"),
    "published_at": (
        "发布时间北京时间",
        "发布时间",
        "时间",
        "日期",
        "published_at",
        "created_at",
        "time",
        "date",
        "datetime",
    ),
    "replies": ("回复", "评论", "replies", "reply", "comments", "comment"),
    "likes": ("点赞", "喜欢", "likes", "like", "favorites", "favorite"),
    "reposts": (
        "转发",
        "转帖",
        "转推",
        "reposts",
        "repost",
        "retweets",
        "retweet",
        "rts",
        "rt",
    ),
    "url": ("链接", "地址", "url", "link", "permalink", "tweet_url"),
}

# Prefer longer header names first so "原文全文" wins over "原文".
_ALIAS_LOOKUP: dict[str, str] = {}
for _field, _aliases in COLUMN_ALIASES.items():
    for _alias in _aliases:
        _ALIAS_LOOKUP[_alias.casefold()] = _field


class CsvError(ValueError):
    """Raised when a posts CSV cannot be read or has no usable columns."""


def _normalize_header(name: str) -> str:
    return name.replace("\ufeff", "").strip().casefold()


def map_headers(fieldnames: list[str] | None) -> dict[str, str]:
    """Map original CSV headers to canonical field names."""
    mapping: dict[str, str] = {}
    if not fieldnames:
        return mapping
    for raw in fieldnames:
        key = _normalize_header(raw)
        canonical = _ALIAS_LOOKUP.get(key)
        if canonical and canonical not in mapping.values():
            mapping[raw] = canonical
    return mapping


def load_posts(path: str | Path, encoding: str | None = None) -> list[Post]:
    """Load posts from a CSV file.

    Accepts the full Chinese schema used in lanv_posts.csv, and also
    files that only have account / text / views (under Chinese or English
    header names). Missing optional columns are filled with empty/zero values.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise CsvError(f"找不到 CSV 文件：{file_path}")

    encodings = [encoding] if encoding else ["utf-8-sig", "utf-8", "gb18030"]
    last_error: Exception | None = None
    rows: list[dict[str, str]] = []
    fieldnames: list[str] | None = None

    for enc in encodings:
        try:
            with file_path.open(encoding=enc, newline="") as handle:
                reader = csv.DictReader(handle)
                fieldnames = reader.fieldnames
                rows = [{key: (value if value is not None else "") for key, value in row.items()} for row in reader]
            last_error = None
            break
        except UnicodeDecodeError as exc:
            last_error = exc
            continue

    if last_error is not None and not rows and fieldnames is None:
        raise CsvError(f"无法按给定编码读取 CSV：{file_path}") from last_error

    mapping = map_headers(fieldnames)
    if not mapping:
        raise CsvError(
            "CSV 没有可识别的列名。至少需要「账号/原文全文/浏览」或 "
            "account/text/views 这类列。"
        )

    posts: list[Post] = []
    for row in rows:
        canonical: dict[str, str] = {}
        for original, field in mapping.items():
            canonical[field] = (row.get(original) or "").strip()

        text = canonical.get("text", "")
        account = canonical.get("account", "") or "未知账号"
        # Skip completely empty rows (all mapped fields blank).
        if not any(canonical.values()):
            continue

        posts.append(
            Post(
                account=account,
                text=text,
                views=parse_number(canonical.get("views", "")),
                topic=canonical.get("topic", ""),
                stance=canonical.get("stance", ""),
                published_at=canonical.get("published_at", ""),
                replies=parse_number(canonical.get("replies", "")),
                likes=parse_number(canonical.get("likes", "")),
                reposts=parse_number(canonical.get("reposts", "")),
                url=canonical.get("url", ""),
            )
        )
    return posts
