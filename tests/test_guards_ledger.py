"""Offline tests: no network, no tokens, no credits spent."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guards  # noqa: E402
from ledger import AlreadyRunning, Ledger, run_lock  # noqa: E402


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data = status, data

    def json(self):
        return {"data": self._data}


class FakeSession:
    def __init__(self, resp):
        self.resp = resp

    def get(self, *a, **k):
        return self.resp


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in list(os.environ):
        if k in guards.PAID_KEYS or k.startswith(("METACULUS", "OPENROUTER", "ASKNEWS", "BOT_")):
            monkeypatch.delenv(k, raising=False)


def set_tokens(mp):
    mp.setenv("BOT_ENABLED", "true")
    mp.setenv("METACULUS_TOKEN", "m")
    mp.setenv("OPENROUTER_API_KEY", "k")
    mp.setenv("ASKNEWS_CLIENT_ID", "a")
    mp.setenv("ASKNEWS_SECRET", "s")


def test_paid_keys_are_removed(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "y")
    removed = guards.strip_paid_keys()
    assert set(removed) == {"OPENAI_API_KEY", "ANTHROPIC_API_KEY"}
    assert "OPENAI_API_KEY" not in os.environ and "ANTHROPIC_API_KEY" not in os.environ


def test_switch_off_by_default():
    with pytest.raises(guards.SwitchedOff):
        guards.check_switch()


def test_missing_tokens(monkeypatch):
    monkeypatch.setenv("METACULUS_TOKEN", "m")
    with pytest.raises(guards.SwitchedOff, match="OPENROUTER_API_KEY"):
        guards.check_tokens()


def test_tokens_ok(monkeypatch):
    set_tokens(monkeypatch)
    guards.check_switch()
    guards.check_tokens()


def test_key_without_limit_is_refused(monkeypatch):
    set_tokens(monkeypatch)
    s = FakeSession(FakeResp(200, {"limit": None, "usage": 3}))
    with pytest.raises(guards.SwitchedOff, match="no spending limit"):
        guards.check_credits(s)


def test_low_credits_switch_off(monkeypatch):
    set_tokens(monkeypatch)
    s = FakeSession(FakeResp(200, {"limit": 100, "limit_remaining": 1.0}))
    with pytest.raises(guards.SwitchedOff, match="nearly used up"):
        guards.check_credits(s)


def test_credits_ok(monkeypatch):
    set_tokens(monkeypatch)
    s = FakeSession(FakeResp(200, {"limit": 100, "limit_remaining": 80}))
    st = guards.check_credits(s)
    assert st.remaining == 80 and st.limit == 100


def test_rejected_key(monkeypatch):
    set_tokens(monkeypatch)
    with pytest.raises(guards.SwitchedOff, match="HTTP 401"):
        guards.check_credits(FakeSession(FakeResp(401, {})))


def test_model_guard():
    guards.assert_models_are_credit_only(
        {"default": "openrouter/anthropic/claude-sonnet-5.5", "researcher": "asknews/news-summaries"}
    )
    for bad in ("gpt-4o", "anthropic/claude-sonnet-5.5", "openrouter/openai/gpt-6.2-sol:online"):
        with pytest.raises(guards.SwitchedOff):
            guards.assert_models_are_credit_only({"default": bad})


def test_bot_llms_are_credit_only():
    from run_bot import build_llms

    llms = build_llms()
    assert set(llms) == {"default", "summarizer", "researcher", "parser"}


def test_ledger_roundtrip(tmp_path):
    p = tmp_path / "answered.json"
    led = Ledger(p)
    assert not led.has(42)
    led.add(42, "https://example/q/42", "minibench")
    assert Ledger(p).has(42) and len(Ledger(p)) == 1


def test_lock_blocks_second_run(tmp_path):
    p = tmp_path / "run.lock"
    with run_lock(p):
        with pytest.raises(AlreadyRunning):
            with run_lock(p):
                pass
    with run_lock(p):
        pass


def test_backtest_scores():
    from backtest import binary_scores

    assert binary_scores(0.5, True)["baseline"] == 0
    assert binary_scores(0.9, True)["brier"] == pytest.approx(0.01)
