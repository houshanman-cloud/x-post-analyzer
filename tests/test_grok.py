import io
import json
import urllib.error

import pytest

from x_post_analyzer.grok import (
    GrokClient,
    GrokError,
    extract_json,
    get_api_key,
    missing_key_message,
)
from x_post_analyzer.models import Post


class FakeResponse:
    def __init__(self, payload, status=200):
        if isinstance(payload, (dict, list)):
            body = json.dumps(payload).encode("utf-8")
        elif isinstance(payload, bytes):
            body = payload
        else:
            body = str(payload).encode("utf-8")
        self._body = body
        self.status = status

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _chat_payload(content):
    return {"choices": [{"message": {"content": content}}]}


def test_get_api_key_reads_and_treats_blank_as_missing():
    assert get_api_key({"XAI_API_KEY": "sk-test"}) == "sk-test"
    assert get_api_key({"XAI_API_KEY": "  "}) is None
    assert get_api_key({}) is None


def test_missing_key_message_mentions_env_name():
    text = missing_key_message()
    assert "XAI_API_KEY" in text
    assert "export" in text


def test_client_requires_key():
    with pytest.raises(GrokError, match="XAI_API_KEY"):
        GrokClient(api_key="")


def test_extract_json_plain_and_fenced():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('```json\n{"a": 2}\n```') == {"a": 2}
    assert extract_json('prefix {"items":[1]} trailing') == {"items": [1]}


def test_classify_posts_batches_and_assigns(monkeypatch):
    calls = []

    def fake_opener(request, timeout=0):
        calls.append(json.loads(request.data.decode("utf-8")))
        user = calls[-1]["messages"][1]["content"]
        items = json.loads(user)
        reply = {
            "items": [
                {"id": items[0]["id"], "topic": "AI科技", "stance": "提问"},
                *([{"id": items[1]["id"], "topic": "币股钱", "stance": "评论观点"}] if len(items) > 1 else []),
            ]
        }
        return FakeResponse(_chat_payload(json.dumps(reply, ensure_ascii=False)))

    client = GrokClient(api_key="dummy-key", model="grok-4", opener=fake_opener)
    posts = [
        Post(account="a", text="claude vs chatgpt", views=1),
        Post(account="a", text="bitcoin dump", views=2),
        Post(account="b", text="third", views=3),
    ]
    client.classify_posts(posts, batch_size=2)

    assert len(calls) == 2
    assert calls[0]["model"] == "grok-4"
    assert posts[0].topic == "AI科技"
    assert posts[0].stance == "提问"
    assert posts[1].topic == "币股钱"
    assert posts[2].topic == "AI科技"  # third item is first of second batch
    # Authorization header should exist but tests must not hard-code secrets.
    # The dummy key is only used inside this test's fake opener.


def test_classify_keeps_existing_when_item_missing():
    def fake_opener(request, timeout=0):
        return FakeResponse(_chat_payload('{"items":[]}'))

    client = GrokClient(api_key="dummy-key", opener=fake_opener)
    posts = [Post(account="a", text="x", views=1, topic="生活", stance="亲身经历")]
    client.classify_posts(posts, batch_size=8)
    assert posts[0].topic == "生活"
    assert posts[0].stance == "亲身经历"


def test_suggest_topics_parses_list():
    def fake_opener(request, timeout=0):
        return FakeResponse(
            _chat_payload('```json\n{"suggestions":["写自己的到账经历","少转述新闻"]}\n```')
        )

    client = GrokClient(api_key="dummy-key", opener=fake_opener)
    ideas = client.suggest_topics("摘要")
    assert ideas == ["写自己的到账经历", "少转述新闻"]


def test_http_error_becomes_grok_error():
    def fake_opener(request, timeout=0):
        raise urllib.error.HTTPError(
            url="https://api.x.ai/v1/chat/completions",
            code=401,
            msg="Unauthorized",
            hdrs=None,
            fp=io.BytesIO(b'{"error":"bad key"}'),
        )

    client = GrokClient(api_key="dummy-key", opener=fake_opener)
    with pytest.raises(GrokError, match="HTTP 401"):
        client.chat([{"role": "user", "content": "hi"}])


def test_malformed_response():
    def fake_opener(request, timeout=0):
        return FakeResponse({"not": "the right shape"})

    client = GrokClient(api_key="dummy-key", opener=fake_opener)
    with pytest.raises(GrokError, match="无法解析"):
        client.chat([{"role": "user", "content": "hi"}])
