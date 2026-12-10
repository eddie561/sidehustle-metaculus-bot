"""
Backtest on RESOLVED questions only. Never posts anything.

Contest rule: no human in the loop. Never look at the bot's forecasts on OPEN
questions and then change the bot. Code changes happen only between questions,
are tested here on questions that have already resolved, and are logged in
CHANGELOG.md.

    uv run python backtest.py --tournament fall-futureeval-2026 --n 10

Uses the same credit-only guards as the live bot (it spends credits).
Caveat: the news search can surface articles written after a question
resolved, so backtest scores look better than live scores. Use it to catch
breakage and compare versions, not to predict the leaderboard.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import math
from datetime import datetime

import guards
from run_bot import LOG_DIR, build_llms, setup_logging

logger = logging.getLogger("backtest")


def binary_scores(p: float, outcome: bool) -> dict:
    p = min(max(p, 0.001), 0.999)
    y = 1.0 if outcome else 0.0
    return {
        "brier": (p - y) ** 2,
        # Metaculus-style baseline score: 100 * log2(p_outcome / 0.5)
        "baseline": 100 * math.log2((p if outcome else 1 - p) / 0.5),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tournament", default="fall-futureeval-2026")
    ap.add_argument("--n", type=int, default=10, help="max questions (credits!)")
    ap.add_argument("--predictions", type=int, default=3)
    args = ap.parse_args()
    setup_logging()

    try:
        status = guards.preflight()
    except guards.SwitchedOff as e:
        logger.info(f"Switched off, no backtest: {e}")
        return 0
    logger.info(f"Credits: ${status.remaining:.2f} left")

    from forecasting_tools import ApiFilter, BinaryQuestion, ForecastReport, MetaculusClient
    from main import FallTemplateBot2026

    guards.strip_paid_keys()
    client = MetaculusClient()
    flt = ApiFilter(
        allowed_tournaments=[args.tournament],
        allowed_statuses=["resolved"],
        allowed_types=["binary", "numeric", "multiple_choice"],
        group_question_mode="unpack_subquestions",
    )
    questions = asyncio.run(
        client.get_questions_matching_filter(flt, num_questions=args.n, randomly_sample=True, error_if_question_target_missed=False)
    )
    questions = [q for q in questions if q.resolution_string not in (None, "annulled", "ambiguous")]
    logger.info(f"Backtesting on {len(questions)} resolved questions from {args.tournament}")

    bot = FallTemplateBot2026(
        research_reports_per_question=1,
        predictions_per_research_report=args.predictions,
        publish_reports_to_metaculus=False,  # never post during a backtest
        skip_previously_forecasted_questions=False,
        llms=build_llms(),
    )
    reports = asyncio.run(bot.forecast_questions(questions, return_exceptions=True))

    rows = []
    for q, r in zip(questions, reports):
        row = {"url": q.page_url, "type": type(q).__name__, "resolution": q.resolution_string}
        if not isinstance(r, ForecastReport):
            row["error"] = repr(r)
        elif isinstance(q, BinaryQuestion):
            row["p_yes"] = r.prediction
            row.update(binary_scores(r.prediction, q.resolution_string == "yes"))
        else:
            row["ok"] = True
        rows.append(row)

    scored = [r for r in rows if "brier" in r]
    summary = {
        "tournament": args.tournament,
        "questions": len(rows),
        "errors": sum("error" in r for r in rows),
        "binary_scored": len(scored),
        "mean_brier": sum(r["brier"] for r in scored) / len(scored) if scored else None,
        "mean_baseline": sum(r["baseline"] for r in scored) / len(scored) if scored else None,
    }
    out = LOG_DIR / f"backtest-{datetime.now():%Y%m%d-%H%M}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=1, default=str))
    logger.info(f"Backtest summary: {summary} -> {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
