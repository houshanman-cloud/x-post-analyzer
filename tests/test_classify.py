from x_post_analyzer.classify import classify_posts, classify_text, score_topics
from x_post_analyzer.models import Post


def test_classify_platform():
    assert classify_text("今天 X 创作者收益到账了，蓝V 认证浏览还差一口气") == "平台/X"
    assert classify_text("刚把马斯克工资提到支付宝，一个帖子帮女朋友涨粉了") == "平台/X"


def test_classify_ai():
    assert classify_text("Claude 和 ChatGPT 对比一下，Grok API 也好用") == "AI科技"
    assert classify_text("黄仁勋在听证会上谈英伟达芯片") == "AI科技"
    assert classify_text("用 7 条提示词让 Claude 把家里 WI-FI 加快") == "AI科技"


def test_classify_money():
    assert classify_text("比特币暴跌，我又被套了，准备抄底 BTC") == "币股钱"
    assert classify_text("纳指都在起飞，美股今天怎么看") == "币股钱"


def test_classify_news():
    assert classify_text("警方通报这起车祸已有多人遇难，法院即将宣判") == "社会新闻"
    assert classify_text("广州增城警方确认他已经被抓") == "社会新闻"


def test_classify_life():
    assert classify_text("早上起来吃了早餐，准备去跑步健身") == "生活"
    assert classify_text("事到如今最对不起的就是家人") == "生活"


def test_classify_other_and_empty():
    assert classify_text("asdf qwer 哈哈今天看了个乐子") == "其他"
    assert classify_text("") == "其他"
    assert classify_text("   ") == "其他"


def test_ai_word_boundary_does_not_match_inside_words():
    # "TAIPAN" should not count as AI
    assert classify_text("This is a TAIPAN story about nothing much") == "其他"


def test_scores_are_positive_for_clear_topics():
    scores = score_topics("比特币 BTC 暴跌，我在币圈被套了")
    assert scores["币股钱"] > scores["AI科技"]
    assert scores["币股钱"] > 0


def test_classify_posts_overwrite_and_keep_existing():
    posts = [
        Post(account="a", text="比特币又暴跌了", views=10, topic="自定义"),
        Post(account="a", text="早上吃了早餐再去健身", views=5, topic=""),
    ]
    classify_posts(posts, overwrite=False)
    assert posts[0].topic == "自定义"
    assert posts[1].topic == "生活"
    classify_posts(posts, overwrite=True)
    assert posts[0].topic == "币股钱"
    assert posts[1].topic == "生活"
