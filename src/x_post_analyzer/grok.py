from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Callable

from x_post_analyzer.models import STANCE_LABELS, TOPIC_LABELS, Post

DEFAULT_API_BASE = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"
DEFAULT_TIMEOUT = 60
API_KEY_ENV = "XAI_API_KEY"

CLASSIFY_SYSTEM_PROMPT = (
    "你是内容分析助手。根据帖子原文，给每条帖子打上「题材」和「表态方式」。\n"
    f"题材只能是：{'、'.join(TOPIC_LABELS)}\n"
    f"表态方式只能是：{'、'.join(STANCE_LABELS)}\n"
    "输入是 JSON 数组，每项有 id 和 text。\n"
    '只返回 JSON 对象：{"items":[{"id":1,"topic":"...","stance":"..."}]}\n'
    "不要输出其他文字。"
)

SUGGEST_SYSTEM_PROMPT = (
    "你是中文区 X 内容创作者的选题顾问。"
    "根据统计摘要，给出 5 到 8 条具体可执行的中文选题建议。\n"
    "面向想学习高浏览、且浏览更稳定的选题的创作者。每条一行，不要客套。\n"
    '只返回 JSON 对象：{"suggestions":["建议1","建议2"]}'
)


class GrokError(RuntimeError):
    """Raised when the Grok API is missing a key or returns an error."""


def get_api_key(environ: dict[str, str] | None = None) -> str | None:
    env = os.environ if environ is None else environ
    key = (env.get(API_KEY_ENV) or "").strip()
    return key or None


def missing_key_message() -> str:
    return (
        f"未检测到环境变量 {API_KEY_ENV}，无法使用 --grok 模式。\n"
        f"请先设置：export {API_KEY_ENV}=你的密钥\n"
        "然后再重新运行命令。密钥不会写入报告或日志。"
    )


def extract_json(text: str) -> Any:
    """Parse JSON from a model reply, allowing optional markdown fences."""
    stripped = text.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", stripped)
    if fenced:
        stripped = fenced.group(1).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start != -1 and end > start:
            return json.loads(stripped[start : end + 1])
        raise


def _normalize_topic(value: str) -> str:
    text = (value or "").strip()
    aliases = {
        "平台x": "平台/X",
        "平台/x": "平台/X",
        "平台X": "平台/X",
        "平台": "平台/X",
        "生活日常": "生活",
        "日常": "生活",
    }
    if text in TOPIC_LABELS:
        return text
    mapped = aliases.get(text) or aliases.get(text.casefold())
    if mapped:
        return mapped
    for label in TOPIC_LABELS:
        if label.casefold() == text.casefold():
            return label
    return "其他"


def _normalize_stance(value: str) -> str:
    text = (value or "").strip()
    if text in STANCE_LABELS:
        return text
    return text or "其他"


class GrokClient:
    """Minimal client for the xAI OpenAI-compatible Chat Completions API."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        api_base: str = DEFAULT_API_BASE,
        timeout: int = DEFAULT_TIMEOUT,
        opener: Callable[..., Any] | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise GrokError(missing_key_message())
        self.api_key = api_key.strip()
        self.model = model
        self.api_base = api_base.rstrip("/")
        self.timeout = timeout
        self._opener = opener or urllib.request.urlopen

    def chat(self, messages: list[dict[str, str]], *, temperature: float = 0.0) -> str:
        url = f"{self.api_base}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
            raise GrokError(
                f"Grok API 请求失败（HTTP {exc.code}）。{detail.strip()[:300]}"
            ) from exc
        except urllib.error.URLError as exc:
            raise GrokError(f"无法连接 Grok API：{exc.reason}") from exc

        try:
            body = json.loads(raw.decode("utf-8"))
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise GrokError("Grok API 返回的数据格式无法解析。") from exc

    def classify_posts(
        self,
        posts: list[Post],
        *,
        batch_size: int = 8,
        text_limit: int = 500,
    ) -> list[Post]:
        if batch_size < 1:
            raise ValueError("batch_size 必须大于 0")
        for start in range(0, len(posts), batch_size):
            chunk = posts[start : start + batch_size]
            payload = [
                {
                    "id": start + index + 1,
                    "text": post.text[:text_limit],
                }
                for index, post in enumerate(chunk)
            ]
            content = self.chat(
                [
                    {"role": "system", "content": CLASSIFY_SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ]
            )
            try:
                parsed = extract_json(content)
                items = parsed.get("items", parsed) if isinstance(parsed, dict) else parsed
            except (json.JSONDecodeError, AttributeError) as exc:
                raise GrokError("Grok 分类结果不是有效 JSON。") from exc

            by_id: dict[int, dict[str, Any]] = {}
            if isinstance(items, list):
                for item in items:
                    try:
                        by_id[int(item["id"])] = item
                    except (KeyError, TypeError, ValueError):
                        continue

            for index, post in enumerate(chunk):
                item = by_id.get(start + index + 1)
                if not item:
                    continue
                post.topic = _normalize_topic(str(item.get("topic", "")))
                post.stance = _normalize_stance(str(item.get("stance", "")))
        return posts

    def suggest_topics(self, summary: str) -> list[str]:
        content = self.chat(
            [
                {"role": "system", "content": SUGGEST_SYSTEM_PROMPT},
                {"role": "user", "content": summary},
            ],
            temperature=0.4,
        )
        try:
            parsed = extract_json(content)
        except json.JSONDecodeError as exc:
            raise GrokError("Grok 选题建议不是有效 JSON。") from exc
        if isinstance(parsed, dict):
            suggestions = parsed.get("suggestions") or parsed.get("ideas") or []
        elif isinstance(parsed, list):
            suggestions = parsed
        else:
            suggestions = []
        return [str(item).strip() for item in suggestions if str(item).strip()]
