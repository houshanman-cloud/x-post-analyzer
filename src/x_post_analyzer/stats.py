from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone, timedelta
from statistics import mean, median

from x_post_analyzer.models import AnalysisResult, GroupStats, Post, TopicStats

BEIJING = timezone(timedelta(hours=8))


def _safe_median(values: list[int]) -> float:
    if not values:
        return 0.0
    return float(median(values))


def _safe_mean(values: list[int]) -> float:
    if not values:
        return 0.0
    return float(mean(values))


def topic_stats(posts: list[Post]) -> list[TopicStats]:
    grouped: dict[str, list[Post]] = defaultdict(list)
    for post in posts:
        label = post.topic.strip() or "其他"
        grouped[label].append(post)

    results: list[TopicStats] = []
    for topic, items in grouped.items():
        views = [item.views for item in items]
        results.append(
            TopicStats(
                topic=topic,
                count=len(items),
                views_median=_safe_median(views),
                views_mean=_safe_mean(views),
                views_max=max(views) if views else 0,
            )
        )
    results.sort(key=lambda item: (item.views_median, item.count, item.views_max), reverse=True)
    return results


def top_posts(posts: list[Post], n: int = 5) -> list[Post]:
    if n < 1:
        return []
    return sorted(posts, key=lambda item: (item.views, item.likes, item.replies), reverse=True)[:n]


def summarize_group(name: str, posts: list[Post], top_n: int = 5) -> GroupStats:
    views = [item.views for item in posts]
    return GroupStats(
        name=name,
        count=len(posts),
        views_median=_safe_median(views),
        views_mean=_safe_mean(views),
        views_max=max(views) if views else 0,
        by_topic=topic_stats(posts),
        top_posts=top_posts(posts, top_n),
    )


def analyze(
    posts: list[Post],
    *,
    source: str,
    classifier: str,
    top_n: int = 5,
    generated_at: str | None = None,
    suggestions: list[str] | None = None,
) -> AnalysisResult:
    stamp = generated_at or datetime.now(BEIJING).strftime("%Y-%m-%d %H:%M:%S") + " 北京时间"
    by_account: dict[str, list[Post]] = defaultdict(list)
    for post in posts:
        by_account[post.account].append(post)

    accounts = [
        summarize_group(account, items, top_n)
        for account, items in by_account.items()
    ]
    accounts.sort(key=lambda item: (item.views_median, item.count, item.views_max), reverse=True)

    return AnalysisResult(
        source=source,
        classifier=classifier,
        generated_at=stamp,
        total_posts=len(posts),
        global_stats=summarize_group("全局", posts, top_n),
        accounts=accounts,
        suggestions=list(suggestions or []),
    )


def suggestion_summary(result: AnalysisResult, preview_limit: int = 80) -> str:
    """Build a compact Chinese summary for the Grok suggestion prompt."""
    lines = [
        f"共 {result.total_posts} 条帖子。",
        f"全局浏览中位数 {result.global_stats.views_median:.0f}，"
        f"均值 {result.global_stats.views_mean:.0f}，"
        f"最高 {result.global_stats.views_max}。",
        "各题材：",
    ]
    for item in result.global_stats.by_topic:
        lines.append(
            f"- {item.topic}：{item.count} 条，中位数 {item.views_median:.0f}，"
            f"均值 {item.views_mean:.0f}，最高 {item.views_max}"
        )
    lines.append("高浏览示例：")
    for post in result.global_stats.top_posts[:8]:
        lines.append(
            f"- {post.views} 浏览｜{post.topic or '未分类'}｜{post.account}｜{post.preview(preview_limit)}"
        )
    return "\n".join(lines)
