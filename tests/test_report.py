from x_post_analyzer.models import Post
from x_post_analyzer.report import render_markdown, render_terminal, write_json, write_markdown
from x_post_analyzer.stats import analyze


def _result():
    posts = [
        Post(
            account="甲 @a",
            text="比特币又暴跌了",
            views=50_000,
            topic="币股钱",
            stance="一句话狠评",
            url="https://x.com/a/1",
        ),
        Post(account="甲 @a", text="早上吃了早餐", views=800, topic="生活"),
        Post(account="乙 @b", text="Claude 比 Gemini 好用", views=12_000, topic="AI科技"),
    ]
    return analyze(
        posts,
        source="demo.csv",
        classifier="rules",
        top_n=3,
        generated_at="2026-12-05 17:00:00 CST",
        suggestions=["少转述新闻，多写自己的判断"],
    )


def test_markdown_contains_core_sections():
    text = render_markdown(_result())
    assert text.startswith("# X 帖子分析报告")
    assert "全局汇总" in text
    assert "按账号" in text
    assert "币股钱" in text
    assert "50,000" in text
    assert "甲 @a" in text
    assert "选题建议" in text
    assert "少转述新闻" in text
    assert "https://x.com/a/1" in text


def test_terminal_contains_core_sections():
    text = render_terminal(_result())
    assert "帖子总数：3" in text
    assert "【全局题材】" in text
    assert "【账号】甲 @a" in text
    assert "【选题建议】" in text


def test_write_markdown_and_json(tmp_path):
    result = _result()
    md = tmp_path / "report.md"
    js = tmp_path / "stats.json"
    write_markdown(result, md)
    write_json(result, js)
    assert md.read_text(encoding="utf-8").startswith("# X 帖子分析报告")
    data = js.read_text(encoding="utf-8")
    assert '"classifier": "rules"' in data
    assert "50,000" not in data  # raw numbers in JSON, not formatted
    assert "50000" in data
