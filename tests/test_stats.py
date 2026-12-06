from x_post_analyzer.models import Post
from x_post_analyzer.stats import analyze, summarize_group, top_posts, topic_stats


def _posts() -> list[Post]:
    return [
        Post(account="甲", text="a1", views=10, topic="AI科技"),
        Post(account="甲", text="a2", views=30, topic="AI科技"),
        Post(account="甲", text="a3", views=50, topic="币股钱", url="https://x.com/a/3"),
        Post(account="乙", text="b1", views=8, topic="生活"),
        Post(account="乙", text="b2", views=12, topic="生活"),
    ]


def test_topic_median_and_mean():
    stats = {item.topic: item for item in topic_stats(_posts())}
    assert stats["AI科技"].count == 2
    assert stats["AI科技"].views_median == 20
    assert stats["AI科技"].views_mean == 20
    assert stats["币股钱"].views_median == 50
    assert stats["生活"].views_median == 10


def test_topic_stats_sorted_by_median():
    ordered = [item.topic for item in topic_stats(_posts())]
    assert ordered[0] == "币股钱"


def test_top_posts_order_and_limit():
    ranked = top_posts(_posts(), n=2)
    assert [post.views for post in ranked] == [50, 30]
    assert top_posts(_posts(), n=0) == []


def test_summarize_group_and_analyze():
    result = analyze(_posts(), source="demo.csv", classifier="rules", top_n=2)
    assert result.total_posts == 5
    assert result.global_stats.views_median == 12
    assert result.global_stats.views_mean == 22
    assert result.global_stats.views_max == 50
    assert result.accounts[0].name == "甲"  # higher median
    assert result.accounts[0].count == 3
    assert result.accounts[0].views_median == 30
    assert len(result.accounts[0].top_posts) == 2
    assert result.accounts[1].name == "乙"
    assert result.accounts[1].views_median == 10


def test_empty_posts():
    result = analyze([], source="empty.csv", classifier="rules")
    assert result.total_posts == 0
    assert result.global_stats.views_median == 0
    assert result.accounts == []
    assert summarize_group("空", []).count == 0
