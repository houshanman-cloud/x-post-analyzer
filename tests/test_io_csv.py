from pathlib import Path

import pytest

from x_post_analyzer.io_csv import CsvError, load_posts, map_headers


def test_load_full_chinese_schema(fixtures_dir: Path):
    posts = load_posts(fixtures_dir / "full_zh.csv")
    assert len(posts) == 4
    assert posts[0].account == "甲 @user_a"
    assert posts[0].topic == "AI科技"
    assert posts[0].stance == "提问"
    assert posts[0].views == 12_000
    assert posts[1].views == 50_000
    assert posts[2].views == 12_000  # 1.2万
    assert posts[2].likes == 30
    assert posts[0].url.startswith("https://x.com/")


def test_load_minimal_columns(fixtures_dir: Path):
    posts = load_posts(fixtures_dir / "minimal.csv")
    assert len(posts) == 2
    assert posts[0].account == "丁"
    assert posts[0].text.startswith("警方通报")
    assert posts[0].views == 3000
    assert posts[0].topic == ""
    assert posts[0].stance == ""
    assert posts[0].url == ""
    assert posts[0].published_at == ""


def test_load_english_headers(fixtures_dir: Path):
    posts = load_posts(fixtures_dir / "english.csv")
    assert len(posts) == 2
    assert posts[0].account == "Eve"
    assert posts[0].views == 2300
    assert "Bitcoin" in posts[0].text


def test_load_multiline_text(fixtures_dir: Path):
    posts = load_posts(fixtures_dir / "multiline.csv")
    assert len(posts) == 1
    assert "第一行" in posts[0].text
    assert "第二行" in posts[0].text
    assert "Grok API" in posts[0].text


def test_load_headers_only(fixtures_dir: Path):
    posts = load_posts(fixtures_dir / "headers_only.csv")
    assert posts == []


def test_skip_blank_rows(fixtures_dir: Path):
    posts = load_posts(fixtures_dir / "blank_rows.csv")
    assert len(posts) == 1
    assert posts[0].account == "戊"
    assert posts[0].views == 450


def test_missing_account_defaults_to_unknown(tmp_path: Path):
    path = tmp_path / "no_account.csv"
    path.write_text("原文全文,浏览\n只写了一句普通的话,99\n", encoding="utf-8")
    posts = load_posts(path)
    assert posts[0].account == "未知账号"
    assert posts[0].views == 99


def test_missing_file():
    with pytest.raises(CsvError, match="找不到 CSV"):
        load_posts("/tmp/definitely-not-a-real-file-xpa.csv")


def test_unrecognizable_headers(fixtures_dir: Path):
    with pytest.raises(CsvError, match="没有可识别的列名"):
        load_posts(fixtures_dir / "bad_headers.csv")


def test_map_headers_prefers_chinese_full_names():
    mapping = map_headers(["账号", "原文全文", "浏览", "题材"])
    assert set(mapping.values()) == {"account", "text", "views", "topic"}
