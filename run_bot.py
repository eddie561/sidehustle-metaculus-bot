"""
Entry point used by the launchd job. One run = check guards, find open
tournament questions the bot hasn't answered, forecast them, post, log, exit.

    uv run python run_bot.py            # normal run (posts to Metaculus)
    uv run python run_bot.py --check    # guards only; prints why it would or wouldn't run

Forecasting logic lives in main.py (the official Metaculus template, mostly
unchanged). This file only adds the safety guards, model pinning, the ledger,
the lock and logging.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import guards
from ledger import AlreadyRunning, Ledger, run_lock

BOT_DIR = guards.BOT_DIR
LOG_DIR = BOT_DIR / "logs"
STATE_DIR = BOT_DIR / "state"

# Models, all through the Metaculus OpenRouter credit key. Prices per 1M tokens
# (in/out) when chosen, Dec 2026: Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50.
DEFAULT_MODEL = os.getenv("BOT_MODEL", "openrouter/anthropic/claude-sonnet-5.5")
HELPER_MODEL = os.getenv("BOT_HELPER_MODEL", "openrouter/anthropic/claude-haiku-5.5")
RESEARCHER = "asknews/news-summaries"

logger = logging.getLogger("side_hustle_bot")


def setup_logging() -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / f"bot-{datetime.now():%Y-%m-%d}.log"
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for h in list(root.handlers):
        root.removeHandler(h)
    fh = logging.FileHandler(log_file)
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    root.addHandler(fh)
    root.addHandler(sh)
    return log_file


def tournaments() -> list[str]:
    raw = os.getenv("BOT_TOURNAMENTS", "").strip()
    if raw:
        return [t.strip() for t in raw.split(",") if t.strip()]
    from forecasting_tools import MetaculusClient

    return [str(MetaculusClient.CURRENT_MINIBENCH_ID), str(MetaculusClient.CURRENT_AI_COMPETITION_ID)]


def build_llms():
    from forecasting_tools import GeneralLlm

    llms = {
        "default": GeneralLlm(model=DEFAULT_MODEL, temperature=0.3, timeout=120, allowed_tries=2),
        "summarizer": GeneralLlm(model=HELPER_MODEL, temperature=0.3, timeout=60, allowed_tries=2),
        "researcher": RESEARCHER,
        "parser": GeneralLlm(model=HELPER_MODEL, temperature=0.0, timeout=60, allowed_tries=2),
    }
    guards.assert_models_are_credit_only(llms)
    return llms


def run(max_questions: int) -> int:
    status = guards.preflight()
    logger.info(f"Credits OK: ${status.remaining:.2f} left of ${status.limit:.2f}")

    # Import the template only after the guards pass (it loads .env on import),
    # then strip paid keys again in case .env re-added any.
    from forecasting_tools import ForecastReport, MetaculusClient
    from main import FallTemplateBot2026

    guards.strip_paid_keys()

    bot = FallTemplateBot2026(
        research_reports_per_question=1,
        predictions_per_research_report=int(os.getenv("BOT_PREDICTIONS_PER_QUESTION", "5")),
        use_research_summary_to_forecast=False,
        publish_reports_to_metaculus=True,
        folder_to_save_reports_to=None,
        skip_previously_forecasted_questions=True,
        extra_metadata_in_explanation=True,
        llms=build_llms(),
    )
    client = MetaculusClient()
    ledger = Ledger(STATE_DIR / "answered.json")

    todo = []
    for t in tournaments():
        try:
            qs = client.get_all_open_questions_from_tournament(t)
        except Exception as e:  # a missing/rotated tournament must not stop the others
            logger.warning(f"Could not list questions for tournament {t}: {e}")
            continue
        for q in qs:
            if q.already_forecasted or ledger.has(q.id_of_question):
                continue
            todo.append((t, q))
    logger.info(f"{len(todo)} open questions not yet answered")
    if not todo:
        return 0
    if len(todo) > max_questions:
        logger.info(f"Capping this run at {max_questions}; the rest wait for the next run")
        todo = todo[:max_questions]

    reports = asyncio.run(bot.forecast_questions([q for _, q in todo], return_exceptions=True))
    failures = 0
    for (t, q), r in zip(todo, reports):
        if isinstance(r, ForecastReport):
            ledger.add(q.id_of_question, q.page_url, t)
            logger.info(f"Answered {q.page_url} ({type(q).__name__})")
        else:
            failures += 1
            logger.error(f"Failed {q.page_url}: {r!r}")
    try:
        bot.log_report_summary(reports)
    except Exception as e:  # the template raises if any question failed
        logger.warning(f"Report summary: {e}")
    try:
        after = guards.fetch_credit_status()
        logger.info(
            f"Run cost about ${status.remaining - after.remaining:.2f}; ${after.remaining:.2f} credits left"
        )
    except guards.SwitchedOff:
        pass
    logger.info(f"Done: {len(todo) - failures} answered, {failures} failed")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="run the guards only")
    parser.add_argument("--max-questions", type=int, default=int(os.getenv("BOT_MAX_QUESTIONS_PER_RUN", "10")))
    args = parser.parse_args()
    setup_logging()

    if args.check:
        try:
            s = guards.preflight()
            logger.info(f"READY: guards pass, ${s.remaining:.2f} credits left")
        except guards.SwitchedOff as e:
            logger.info(f"SWITCHED OFF: {e}")
        return 0

    try:
        with run_lock(STATE_DIR / "run.lock"):
            return run(args.max_questions)
    except guards.SwitchedOff as e:
        logger.info(f"Switched off, not running: {e}")
        return 0
    except AlreadyRunning:
        logger.info("Another run is still going; skipping this one")
        return 0


if __name__ == "__main__":
    sys.exit(main())
