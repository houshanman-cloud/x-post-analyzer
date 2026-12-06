from __future__ import annotations

import json
from pathlib import Path

from x_post_analyzer.models import AnalysisResult, GroupStats, Post
from x_post_analyzer.numbers import format_number

CLASSIFIER_LABELS = {
    "rules": "本地关键词规则",
    "grok": "Grok API",
    "existing": "CSV 原有题材（缺省处用关键词规则补全）",
}


def _classifier_label(name: str) -> str:
    return CLASSIFIER_LABELS.get(name, name)


def _post_line(post: Post, index: int) -> list[str]:
    topic = post.topic or "未分类"
    stance = f"｜{post.stance}" if post.stance else ""
    lines = [
        f"{index}. {format_number(post.views)} 浏览｜{topic}{stance}｜{post.account}",
        f"   {post.preview(80)}",
    ]
    if post.url:
        lines.append(f"   {post.url}")
    if post.published_at:
        lines.append(f"   发布时间：{post.published_at}")
    return lines


def _group_markdown(group: GroupStats, heading: str | None = None) -> list[str]:
    lines: list[str] = []
    if heading:
        lines.extend([heading, ""])
    lines.extend([
        f"- 帖子数：{group.count}",
        f"- 浏览中位数：{format_number(group.views_median)}",
        f"- 浏览均值：{format_number(group.views_mean)}",
        f"- 最高浏览：{format_number(group.views_max)}",
        "",
        "各题材：",
        "",
        "| 题材 | 帖子数 | 浏览中位数 | 浏览均值 | 最高浏览 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    if group.by_topic:
        for item in group.by_topic:
            lines.append(
                f"| {item.topic} | {item.count} | {format_number(item.views_median)} "
                f"| {format_number(item.views_mean)} | {format_number(item.views_max)} |"
            )
    else:
        lines.append("| （无） | 0 | 0 | 0 | 0 |")
    lines.extend(["", f"浏览最高的 {len(group.top_posts)} 条：", ""])
    if not group.top_posts:
        lines.append("暂无帖子。")
    else:
        for index, post in enumerate(group.top_posts, start=1):
            lines.extend(_post_line(post, index))
    lines.append("")
    return lines


def render_markdown(result: AnalysisResult) -> str:
    lines = [
        "# X 帖子分析报告",
        "",
        f"- 数据来源：`{result.source}`",
        f"- 生成时间：{result.generated_at}",
        f"- 分类方式：{_classifier_label(result.classifier)}",
        f"- 帖子总数：{result.total_posts}",
        "",
        "## 全局汇总",
        "",
    ]
    lines.extend(_group_markdown(result.global_stats))
    lines.extend(["## 按账号", ""])
    if not result.accounts:
        lines.append("没有可汇总的账号。")
        lines.append("")
    else:
        for group in result.accounts:
            lines.extend(_group_markdown(group, f"### {group.name}"))
    if result.suggestions:
        lines.extend(["## 选题建议", ""])
        for item in result.suggestions:
            lines.append(f"- {item}")
        lines.append("")
    return "\n".join(lines).lstrip() + "\n"


def render_terminal(result: AnalysisResult) -> str:
    width = 60
    divider = "=" * width
    thin = "-" * width
    lines = [
        divider,
        "X 帖子分析报告",
        divider,
        f"来源：{result.source}",
        f"时间：{result.generated_at}",
        f"分类：{_classifier_label(result.classifier)}",
        f"帖子总数：{result.total_posts}",
        f"全局浏览中位数：{format_number(result.global_stats.views_median)}",
        f"全局浏览均值：{format_number(result.global_stats.views_mean)}",
        f"全局最高浏览：{format_number(result.global_stats.views_max)}",
        thin,
        "【全局题材】",
    ]
    if result.global_stats.by_topic:
        for item in result.global_stats.by_topic:
            lines.append(
                f"  {item.topic}：{item.count} 条｜中位数 {format_number(item.views_median)}"
                f"｜均值 {format_number(item.views_mean)}｜最高 {format_number(item.views_max)}"
            )
    else:
        lines.append("  （无）")

    lines.append(thin)
    lines.append("【全局 Top 帖子】")
    if not result.global_stats.top_posts:
        lines.append("  （无）")
    else:
        for index, post in enumerate(result.global_stats.top_posts, start=1):
            lines.append(
                f"  {index}. {format_number(post.views)} 浏览｜{post.topic or '未分类'}"
                f"｜{post.account}｜{post.preview(36)}"
            )
            if post.url:
                lines.append(f"     {post.url}")

    for group in result.accounts:
        lines.append(thin)
        lines.append(f"【账号】{group.name}")
        lines.append(
            f"  帖子 {group.count}｜中位数 {format_number(group.views_median)}"
            f"｜均值 {format_number(group.views_mean)}｜最高 {format_number(group.views_max)}"
        )
        for item in group.by_topic:
            lines.append(
                f"  - {item.topic}：{item.count} 条｜中位数 {format_number(item.views_median)}"
            )
        for index, post in enumerate(group.top_posts, start=1):
            lines.append(
                f"  Top{index} {format_number(post.views)} 浏览｜{post.topic or '未分类'}"
                f"｜{post.preview(36)}"
            )
            if post.url:
                lines.append(f"       {post.url}")

    if result.suggestions:
        lines.append(thin)
        lines.append("【选题建议】")
        for item in result.suggestions:
            lines.append(f"  - {item}")

    lines.append(divider)
    return "\n".join(lines) + "\n"


def write_markdown(result: AnalysisResult, path: str | Path) -> Path:
    output = Path(path)
    output.write_text(render_markdown(result), encoding="utf-8")
    return output


def write_json(result: AnalysisResult, path: str | Path) -> Path:
    output = Path(path)
    output.write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output
