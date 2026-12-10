"""
Safety guards. They run before anything else and decide whether the bot may run.

The money rule: model calls go ONLY through the free OpenRouter credit key that
Metaculus grants tournament bots. No other paid key may ever be used, and never
Eddie's Claude subscription. If the credit key is missing, has no spending
limit, or is nearly used up, the bot stays switched off (exits quietly, code 0).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import requests

BOT_DIR = Path(__file__).resolve().parent

# Keys for paid services the bot must never use. forecasting-tools prefers
# OpenAI/Anthropic keys over OpenRouter when they exist, so they are removed
# from the process before any model is created.
PAID_KEYS = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "ANTHROPIC_AUTH_TOKEN",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "XAI_API_KEY",
    "PERPLEXITY_API_KEY",
    "EXA_API_KEY",
    "KEENABLE_API_KEY",
    "MISTRAL_API_KEY",
    "TOGETHER_API_KEY",
    "DEEPSEEK_API_KEY",
    "AZURE_API_KEY",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
)

PLACEHOLDERS = {"", "REPLACE_ME", "paste-here", "1234567890"}

# Stop before the credits run dry, so a run never starts that could overdraw.
MIN_CREDIT_USD = float(os.getenv("MIN_CREDIT_USD", "2.0"))

OPENROUTER_KEY_URL = "https://openrouter.ai/api/v1/key"


class SwitchedOff(Exception):
    """The bot must not run. The message says why, in plain words."""


@dataclass
class CreditStatus:
    limit: float
    remaining: float


def _real(name: str) -> str | None:
    val = (os.getenv(name) or "").strip()
    return None if val in PLACEHOLDERS else val


def load_env(env_file: Path | None = None) -> None:
    """Load bot/.env, letting it override anything inherited from the shell."""
    import dotenv

    dotenv.load_dotenv(env_file or BOT_DIR / ".env", override=True)


def strip_paid_keys() -> list[str]:
    removed = [k for k in PAID_KEYS if k in os.environ]
    for k in removed:
        del os.environ[k]
    return removed


def check_switch() -> None:
    if (os.getenv("BOT_ENABLED") or "").strip().lower() not in {"1", "true", "yes", "on"}:
        raise SwitchedOff("BOT_ENABLED is not 'true' in bot/.env")


def check_tokens() -> None:
    missing = [n for n in ("METACULUS_TOKEN", "OPENROUTER_API_KEY") if not _real(n)]
    has_asknews = (_real("ASKNEWS_CLIENT_ID") and _real("ASKNEWS_SECRET")) or _real(
        "ASKNEWS_API_KEY"
    )
    if not has_asknews:
        missing.append("ASKNEWS_CLIENT_ID + ASKNEWS_SECRET (or ASKNEWS_API_KEY)")
    if missing:
        raise SwitchedOff("missing tokens: " + ", ".join(missing))


def fetch_credit_status(session: requests.Session | None = None) -> CreditStatus:
    """Ask OpenRouter about the key itself. Refuse keys without a spending limit:
    the Metaculus credit key always has one, and a limit also caps any spend."""
    key = _real("OPENROUTER_API_KEY")
    if not key:
        raise SwitchedOff("no OpenRouter credit key")
    http = session or requests
    try:
        resp = http.get(
            OPENROUTER_KEY_URL, headers={"Authorization": f"Bearer {key}"}, timeout=20
        )
    except requests.RequestException as e:
        raise SwitchedOff(f"could not reach OpenRouter to check credits: {e}") from e
    if resp.status_code != 200:
        raise SwitchedOff(f"OpenRouter rejected the key (HTTP {resp.status_code})")
    data = (resp.json() or {}).get("data") or {}
    limit = data.get("limit")
    if limit is None:
        raise SwitchedOff(
            "this OpenRouter key has no spending limit, so it is not a Metaculus "
            "credit key; refusing to spend on it"
        )
    remaining = data.get("limit_remaining")
    if remaining is None:
        remaining = float(limit) - float(data.get("usage") or 0)
    return CreditStatus(limit=float(limit), remaining=float(remaining))


def check_credits(session: requests.Session | None = None) -> CreditStatus:
    status = fetch_credit_status(session)
    if status.remaining < MIN_CREDIT_USD:
        raise SwitchedOff(
            f"credits nearly used up (${status.remaining:.2f} left of ${status.limit:.2f})"
        )
    return status


def assert_models_are_credit_only(llms: dict) -> None:
    """Every model name must route through OpenRouter (the credit key)."""
    for purpose, llm in llms.items():
        name = getattr(llm, "model", llm)
        if not isinstance(name, str):
            raise SwitchedOff(f"unexpected model config for {purpose!r}")
        if purpose == "researcher" and name.startswith("asknews/"):
            continue
        if not name.startswith("openrouter/"):
            raise SwitchedOff(f"model for {purpose!r} is not an OpenRouter credit model: {name}")
        if name.endswith(":online"):
            raise SwitchedOff(f"{name}: ':online' web search is billed outside the credits")


def preflight(session: requests.Session | None = None) -> CreditStatus:
    """Everything that must hold before a run. Raises SwitchedOff otherwise."""
    load_env()
    strip_paid_keys()
    check_switch()
    check_tokens()
    return check_credits(session)
