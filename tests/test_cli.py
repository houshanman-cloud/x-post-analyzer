from pathlib import Path

from x_post_analyzer.cli import main


def test_cli_writes_report_for_minimal_csv(fixtures_dir: Path, tmp_path: Path, capsys):
    output = tmp_path / "report.md"
    json_path = tmp_path / "out.json"
    code = main(
        [
            str(fixtures_dir / "minimal.csv"),
            "-o",
            str(output),
            "--json",
            str(json_path),
            "--top",
            "3",
        ]
    )
    assert code == 0
    text = output.read_text(encoding="utf-8")
    assert "X 帖子分析报告" in text
    assert "社会新闻" in text  # 警方通报车祸
    assert json_path.is_file()
    captured = capsys.readouterr()
    assert "已写入报告" in captured.out
    assert "全局" in captured.out or "帖子总数" in captured.out


def test_cli_use_existing_keeps_csv_topics(fixtures_dir: Path, tmp_path: Path):
    output = tmp_path / "report.md"
    code = main(
        [
            str(fixtures_dir / "full_zh.csv"),
            "-o",
            str(output),
            "--use-existing",
        ]
    )
    assert code == 0
    text = output.read_text(encoding="utf-8")
    # Original tag 平台X is kept; the blank row is filled by rules as 生活
    assert "平台X" in text
    assert "生活" in text


def test_cli_grok_without_key_exits_cleanly(fixtures_dir: Path, tmp_path: Path, monkeypatch, capsys):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    output = tmp_path / "report.md"
    code = main(
        [
            str(fixtures_dir / "minimal.csv"),
            "-o",
            str(output),
            "--grok",
        ]
    )
    assert code == 2
    err = capsys.readouterr().err
    assert "XAI_API_KEY" in err
    assert not output.exists()


def test_cli_missing_file(capsys):
    code = main(["/tmp/no-such-x-post-analyzer.csv"])
    assert code == 1
    assert "找不到 CSV" in capsys.readouterr().err


def test_cli_invalid_top(fixtures_dir: Path, capsys):
    code = main([str(fixtures_dir / "minimal.csv"), "--top", "0"])
    assert code == 1
    assert "--top" in capsys.readouterr().err


def test_cli_on_sample(sample_csv: Path, tmp_path: Path):
    output = tmp_path / "sample_report.md"
    code = main([str(sample_csv), "-o", str(output), "--json", str(tmp_path / "s.json")])
    assert code == 0
    text = output.read_text(encoding="utf-8")
    assert "帖子总数：48" in text
    assert "全局汇总" in text
    assert "按账号" in text
