from __future__ import annotations

import re

from x_post_analyzer.models import TOPIC_LABELS, Post

# (topic, ((keyword, weight), ...))
# Latin-only keywords are matched with word boundaries; mixed/Chinese as substrings.
_TOPIC_KEYWORDS: tuple[tuple[str, tuple[tuple[str, int], ...]], ...] = (
    (
        "平台/X",
        (
            ("创作者收益", 6),
            ("认证浏览", 6),
            ("认证用户浏览", 6),
            ("马斯克工资", 5),
            ("X Premium", 5),
            ("Premium+", 4),
            ("蓝V", 5),
            ("蓝勾", 4),
            ("社区附注", 4),
            ("Community Notes", 4),
            ("影子封禁", 4),
            ("shadowban", 4),
            ("涨粉", 4),
            ("掉粉", 3),
            ("互关", 3),
            ("推特", 4),
            ("Twitter", 4),
            ("在X上", 4),
            ("在 𝕏 上", 4),
            ("𝕏 上", 4),
            ("发帖", 3),
            ("限流", 3),
            ("推荐算法", 3),
            ("转推", 3),
            ("推文", 3),
            ("玩X", 3),
            ("上X", 2),
            ("开会员", 2),
            ("流量", 2),
            ("粉丝", 2),
        ),
    ),
    (
        "AI科技",
        (
            ("ChatGPT", 5),
            ("GPT-4", 5),
            ("GPT-5", 5),
            ("Claude", 5),
            ("Anthropic", 5),
            ("Gemini", 5),
            ("OpenAI", 5),
            ("DeepSeek", 5),
            ("深度求索", 4),
            ("大模型", 5),
            ("人工智能", 5),
            ("英伟达", 5),
            ("NVIDIA", 5),
            ("Nvidia", 5),
            ("黄仁勋", 5),
            ("Grok", 5),
            ("xAI", 4),
            ("Codex", 4),
            ("Cursor", 4),
            ("Copilot", 4),
            ("Midjourney", 4),
            ("LLM", 4),
            ("提示词", 4),
            ("智能体", 4),
            ("算力", 4),
            ("AGI", 4),
            ("机器学习", 4),
            ("神经网络", 4),
            ("Qwen", 4),
            ("AIGC", 4),
            ("通义千问", 4),
            ("千问", 3),
            ("GPT", 4),
            ("Sora", 3),
            ("数据中心", 3),
            ("豆包", 3),
            ("文心", 3),
            ("AMD", 3),
            ("GPU", 3),
            ("AI", 4),
            ("prompt", 3),
            ("token", 2),
            ("芯片", 2),
        ),
    ),
    (
        "币股钱",
        (
            ("比特币", 6),
            ("Bitcoin", 5),
            ("加密货币", 5),
            ("以太坊", 5),
            ("Ethereum", 5),
            ("币圈", 5),
            ("美股", 5),
            ("纳斯达克", 5),
            ("纳指", 5),
            ("A股", 5),
            ("股市", 5),
            ("区块链", 4),
            ("Solana", 4),
            ("Web3", 4),
            ("港股", 4),
            ("抄底", 4),
            ("被套", 4),
            ("套牢", 4),
            ("牛市", 4),
            ("熊市", 4),
            ("爆仓", 4),
            ("美联储", 4),
            ("金价", 4),
            ("BTC", 5),
            ("ETH", 4),
            ("股票", 4),
            ("合约", 3),
            ("期货", 3),
            ("杠杆", 3),
            ("理财", 3),
            ("投资", 3),
            ("加息", 3),
            ("降息", 3),
            ("ETF", 3),
            ("财报", 3),
            ("仓位", 3),
            ("房价", 3),
            ("空投", 3),
            ("暴跌", 3),
            ("暴涨", 3),
            ("亏钱", 3),
            ("市值", 2),
            ("贷款", 2),
            ("赚钱", 2),
        ),
    ),
    (
        "社会新闻",
        (
            ("警方通报", 6),
            ("官方通报", 5),
            ("嫌疑人", 5),
            ("警方", 5),
            ("逮捕", 5),
            ("遇难", 5),
            ("身亡", 5),
            ("车祸", 5),
            ("法院", 4),
            ("判决", 4),
            ("宣判", 4),
            ("被抓", 4),
            ("案件", 4),
            ("地震", 4),
            ("火灾", 4),
            ("酒驾", 4),
            ("空袭", 4),
            ("贪污", 4),
            ("入狱", 4),
            ("警察", 3),
            ("事故", 3),
            ("爆炸", 3),
            ("诈骗案", 4),
            ("电信诈骗", 4),
            ("判了", 3),
        ),
    ),
    (
        "生活",
        (
            ("早上好", 4),
            ("早餐", 4),
            ("早饭", 4),
            ("午饭", 4),
            ("晚饭", 4),
            ("健身", 4),
            ("家人", 4),
            ("吃饭", 3),
            ("睡觉", 3),
            ("一觉", 3),
            ("跑步", 3),
            ("上班", 3),
            ("下班", 3),
            ("咖啡", 3),
            ("天气", 3),
            ("旅行", 3),
            ("牛肉面", 3),
            ("周末", 2),
            ("日常", 2),
            ("焦虑", 2),
        ),
    ),
)

# Tie-break order: more operational/vertical topics win over generic life/other.
_TIE_PRIORITY = {name: index for index, name in enumerate(TOPIC_LABELS)}

_LATIN_ONLY = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+\- ]*$")


def _compile_rules() -> list[tuple[str, list[tuple[re.Pattern[str], int]]]]:
    compiled: list[tuple[str, list[tuple[re.Pattern[str], int]]]] = []
    for topic, keywords in _TOPIC_KEYWORDS:
        patterns: list[tuple[re.Pattern[str], int]] = []
        for word, weight in keywords:
            escaped = re.escape(word)
            if _LATIN_ONLY.match(word):
                pattern = re.compile(rf"\b{escaped}\b", re.IGNORECASE)
            else:
                pattern = re.compile(escaped, re.IGNORECASE)
            patterns.append((pattern, weight))
        compiled.append((topic, patterns))
    return compiled


_COMPILED_RULES = _compile_rules()


def score_topics(text: str) -> dict[str, int]:
    """Return a weight total for each topic. Empty/blank text scores all zeros."""
    scores = {topic: 0 for topic in TOPIC_LABELS}
    if not text or not text.strip():
        return scores
    for topic, patterns in _COMPILED_RULES:
        total = 0
        for pattern, weight in patterns:
            if pattern.search(text):
                total += weight
        scores[topic] = total
    return scores


def classify_text(text: str) -> str:
    """Assign a topic label using local keyword rules."""
    scores = score_topics(text)
    best_topic = "其他"
    best_score = 0
    for topic, score in scores.items():
        if score <= 0:
            continue
        if score > best_score or (
            score == best_score
            and best_topic != "其他"
            and _TIE_PRIORITY.get(topic, 99) < _TIE_PRIORITY.get(best_topic, 99)
        ) or (score == best_score and best_topic == "其他"):
            best_topic = topic
            best_score = score
    if best_score <= 0:
        return "其他"
    return best_topic


def classify_posts(posts: list[Post], *, overwrite: bool = True) -> list[Post]:
    """Fill topic labels with keyword rules. If overwrite is False, only fill blanks."""
    for post in posts:
        if overwrite or not post.topic.strip():
            post.topic = classify_text(post.text)
    return posts
