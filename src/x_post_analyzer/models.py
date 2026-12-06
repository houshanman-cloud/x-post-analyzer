from __future__ import annotations

from dataclasses import asdict, dataclass, field


TOPIC_LABELS: tuple[str, ...] = (
    "平台/X",
    "AI科技",
    "币股钱",
    "社会新闻",
    "生活",
    "其他",
)

STANCE_LABELS: tuple[str, ...] = (
    "亲身经历",
    "评论观点",
    "提问",
    "一句话狠评",
    "新闻转述",
    "列表盘点",
    "其他",
)


@dataclass
class Post:
    account: str
    text: str
    views: int
    topic: str = ""
    stance: str = ""
    published_at: str = ""
    replies: int = 0
    likes: int = 0
    reposts: int = 0
    url: str = ""

    def preview(self, length: int = 42) -> str:
        collapsed = " ".join(self.text.split())
        if len(collapsed) <= length:
            return collapsed
        return collapsed[:length] + "…"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class TopicStats:
    topic: str
    count: int
    views_median: float
    views_mean: float
    views_max: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class GroupStats:
    name: str
    count: int
    views_median: float
    views_mean: float
    views_max: int
    by_topic: list[TopicStats] = field(default_factory=list)
    top_posts: list[Post] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "count": self.count,
            "views_median": self.views_median,
            "views_mean": self.views_mean,
            "views_max": self.views_max,
            "by_topic": [item.to_dict() for item in self.by_topic],
            "top_posts": [post.to_dict() for post in self.top_posts],
        }


@dataclass
class AnalysisResult:
    source: str
    classifier: str
    generated_at: str
    total_posts: int
    global_stats: GroupStats
    accounts: list[GroupStats] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "classifier": self.classifier,
            "generated_at": self.generated_at,
            "total_posts": self.total_posts,
            "global": self.global_stats.to_dict(),
            "accounts": [item.to_dict() for item in self.accounts],
            "suggestions": list(self.suggestions),
        }
