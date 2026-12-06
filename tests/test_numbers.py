from x_post_analyzer.numbers import format_number, parse_number


def test_parse_plain_int():
    assert parse_number("3215") == 3215
    assert parse_number(3215) == 3215
    assert parse_number(12.6) == 13


def test_parse_commas():
    assert parse_number("50,000") == 50_000
    assert parse_number("1,234,567") == 1_234_567
    assert parse_number("12，345") == 12_345


def test_parse_chinese_units():
    assert parse_number("1.2万") == 12_000
    assert parse_number("1,2万") == 12_000
    assert parse_number("3亿") == 300_000_000
    assert parse_number("1.5w") == 15_000


def test_parse_english_units():
    assert parse_number("2.3k") == 2300
    assert parse_number("1.5K") == 1500
    assert parse_number("2.3M") == 2_300_000


def test_parse_empty_and_junk():
    assert parse_number("") == 0
    assert parse_number(None) == 0
    assert parse_number("  ") == 0
    assert parse_number("n/a") == 0


def test_format_number():
    assert format_number(12000) == "12,000"
    assert format_number(12000.0) == "12,000"
    assert format_number(12.5) == "12.5"
