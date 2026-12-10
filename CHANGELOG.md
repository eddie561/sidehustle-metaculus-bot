# Changelog

Every code change goes here, with the date and the reason. Changes happen only between
questions and are tested only on resolved questions (contest rule: no human in the loop).

## 2026-12-09: first version (not yet running)
- Started from the official Metaculus template (metac-bot-template commit 59fd2fa,
  forecasting-tools 0.3.5). The forecasting logic in `main.py` is unchanged.
- Added `guards.py`: runs only on the Metaculus OpenRouter credit key (it must have a
  spending limit and at least $2 left), deletes any other AI key from the environment,
  refuses non-OpenRouter models and ':online' search, and has an on/off switch (`BOT_ENABLED`).
- Added `run_bot.py`: pinned models (Claude Sonnet 5.5 to forecast, Claude Haiku 5.5 to
  parse and summarize, both through OpenRouter credits), AskNews for news, 5 forecasts
  per question combined, MiniBench plus the current FutureEval season, at most 10
  questions per run, logs in `logs/`.
- Added `ledger.py`: a local list of answered questions on top of Metaculus's own check,
  and a lock so two runs never overlap.
- Added `backtest.py` (resolved questions only, never posts), offline tests, the launchd
  job (every 20 minutes) and its wrapper.

## 2026-12-09: code made public
- Eddie approved open-sourcing. Public repo: https://github.com/eddie561/sidehustle-metaculus-bot
  (this folder, pushed with `git subtree split --prefix=bot`; the sync command is in
  `docs/ENGINE2.md`). No code change.

## 2026-12-09: license and key helper
- Added `LICENSE` + `NOTICE` (MIT for this repo's own files; the Metaculus template files are excluded
  and stay its authors') and `add_keys.sh` (pop-up boxes to paste keys into `.env`).
  No forecasting code changed.
