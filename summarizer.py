import os

from anthropic import Anthropic
from anthropic.types import TextBlock

MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")
BASE_URL = os.getenv("ANTHROPIC_BASE_URL")


def _client() -> Anthropic:
    kwargs = {"api_key": os.getenv("ANTHROPIC_API_KEY")}
    if BASE_URL:
        kwargs["base_url"] = BASE_URL
    return Anthropic(**kwargs)


def _extract_text(resp) -> str:
    """Extract text from response, skipping ThinkingBlock items."""
    for block in resp.content:
        if isinstance(block, TextBlock):
            return block.text.strip()
    return ""


def _call_claude(system: str, prompt: str, max_tokens: int = 400) -> str:
    client = _client()
    kwargs = {
        "model": MODEL,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": prompt}],
    }
    # Try to disable thinking for non-Anthropic backends that support it
    try:
        kwargs["thinking"] = {"type": "disabled"}
        resp = client.messages.create(**kwargs)
        return _extract_text(resp)
    except Exception:
        del kwargs["thinking"]
        resp = client.messages.create(**kwargs)
        return _extract_text(resp)


def summarize_repo(repo: dict, readme: str | None) -> str:
    """Generate a Chinese summary for a single repository."""
    name = repo.get("full_name", "")
    description = repo.get("description", "") or "无描述"
    language = repo.get("language", "未知")
    stars = repo.get("stargazers_count", 0)
    url = repo.get("html_url", "")
    readme_text = readme or "无 README"

    prompt = f"""你是一位技术编辑，请根据以下 GitHub 仓库信息，用中文写一段约 200 字的摘要。

项目名称: {name}
描述: {description}
主要语言: {language}
Stars: {stars}
URL: {url}

README 内容:
---
{readme_text}
---

摘要应包含：
1. 项目核心功能（一句话说清楚它做什么）
2. 技术亮点或独特之处
3. 为什么最近值得关注

请直接输出摘要，不需要标题或前缀。"""

    return _call_claude(
        "你是一位专业的技术编辑，擅长用简洁清晰的中文总结技术项目。",
        prompt,
        max_tokens=400,
    )


def generate_digest(repos_with_readmes: list[tuple[dict, str | None]]) -> str:
    """Generate a combined daily digest from all repos."""
    summaries = []
    for repo, readme in repos_with_readmes:
        summary = summarize_repo(repo, readme)
        name = repo.get("full_name", "")
        url = repo.get("html_url", "")
        stars = repo.get("stargazers_count", 0)
        summaries.append(
            f"### [{name}]({url})  ⭐ {stars}\n\n{summary}"
        )

    digest_body = "\n\n".join(summaries)

    intro = _call_claude(
        "你是一位专业的技术编辑，擅长用简洁明了的中文撰写技术日报。",
        (
            "以下是今日 GitHub AI 热门项目的中文摘要合集。请用 2-3 句话写一个简短的开场白，"
            "概括今日趋势（比如：今天以多模态模型和 Agent 框架为主），然后直接输出。\n\n"
            + digest_body
        ),
        max_tokens=200,
    )

    return f"# 🤖 GitHub AI 每日速报\n\n{intro}\n\n---\n\n{digest_body}"
