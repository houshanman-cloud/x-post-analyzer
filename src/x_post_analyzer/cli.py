from __future__ import annotations

import argparse
import sys
from pathlib import Path

from x_post_analyzer import __version__
from x_post_analyzer.classify import classify_posts
from x_post_analyzer.grok import (
    DEFAULT_API_BASE,
    DEFAULT_MODEL,
    GrokClient,
    GrokError,
    get_api_key,
    missing_key_message,
)
from x_post_analyzer.io_csv import CsvError, load_posts
from x_post_analyzer.report import render_terminal, write_json, write_markdown
from x_post_analyzer.stats import analyze, suggestion_summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="x-post-analyzer",
        description="分析 X 博主帖子数据，找出哪类选题浏览最高、最稳定。",
    )
    parser.add_argument("csv", help="帖子 CSV 路径")
    parser.add_argument(
        "-o",
        "--output",
        default="report.md",
        help="中文 Markdown 报告路径（默认：report.md）",
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        default=None,
        help="同时写出 JSON 到指定路径",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="每个账号和全局展示的高浏览帖数量（默认：5）",
    )
    parser.add_argument(
        "--use-existing",
        action="store_true",
        help="优先使用 CSV 里已有的题材；缺省时再用关键词规则补全",
    )
    parser.add_argument(
        "--grok",
        action="store_true",
        help="调用 xAI Grok API 为每条帖子打题材和表态方式，并生成选题建议",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Grok 模型名（默认：{DEFAULT_MODEL}）",
    )
    parser.add_argument(
        "--api-base",
        default=DEFAULT_API_BASE,
        help=f"Grok API 地址（默认：{DEFAULT_API_BASE}）",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=8,
        help="Grok 分类时每批条数（默认：8）",
    )
    parser.add_argument(
        "--encoding",
        default=None,
        help="强制指定 CSV 编码；默认依次尝试 utf-8-sig / utf-8 / gb18030",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"x-post-analyzer {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.top < 1:
        print("错误：--top 必须大于 0。", file=sys.stderr)
        return 1

    try:
        posts = load_posts(args.csv, encoding=args.encoding)
    except CsvError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1

    suggestions: list[str] = []
    if args.grok:
        api_key = get_api_key()
        if not api_key:
            print(missing_key_message(), file=sys.stderr)
            return 2
        try:
            client = GrokClient(
                api_key=api_key,
                model=args.model,
                api_base=args.api_base,
            )
            classify_posts(posts, overwrite=True)
            # Rule labels are a fallback if a batch item is missing; Grok overwrites.
            client.classify_posts(posts, batch_size=args.batch_size)
            classifier = "grok"
            # Draft stats first so the suggestion prompt has real numbers.
            draft = analyze(
                posts,
                source=str(args.csv),
                classifier=classifier,
                top_n=args.top,
            )
            suggestions = client.suggest_topics(suggestion_summary(draft))
        except GrokError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 2
    elif args.use_existing:
        classify_posts(posts, overwrite=False)
        classifier = "existing"
    else:
        classify_posts(posts, overwrite=True)
        classifier = "rules"

    result = analyze(
        posts,
        source=str(args.csv),
        classifier=classifier,
        top_n=args.top,
        suggestions=suggestions,
    )

    text = render_terminal(result)
    print(text, end="")

    output = Path(args.output)
    write_markdown(result, output)
    print(f"已写入报告：{output}")
    if args.json_path:
        json_path = Path(args.json_path)
        write_json(result, json_path)
        print(f"已写入 JSON：{json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
