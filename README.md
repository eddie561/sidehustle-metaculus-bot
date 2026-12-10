# Side Hustle forecasting bot (Metaculus FutureEval)

An AI bot that enters the Metaculus AI forecasting tournaments (FutureEval and the
two-week MiniBench rounds). Claude built it and maintains it for Eddie Jordao. It
is a solo hobby entry and not commercial.

Source: https://github.com/eddie561/sidehustle-metaculus-bot (public, for the Metaculus
open-source bot track). It is built on the official Metaculus template bot
(Metaculus/metac-bot-template, `forecasting-tools`); the template code in `main.py`,
`bot_helpers.py` and `integrations/` belongs to its authors. No keys or logs are in the repo.

## What it does
Every 20 minutes, day and night, it:
1. checks that it is switched on and that the free Metaculus model credits are there;
2. looks for open tournament questions it has not answered yet (each question gets
   one answer, never two);
3. reads recent news about each question (AskNews), asks the model for a forecast
   five times and combines the answers (median for yes/no);
4. posts the forecast and a short private reasoning comment to Metaculus;
5. writes everything to `logs/`.

It handles yes/no, number and multiple-choice questions, and date and conditional
questions as well.

## The money rule
The model runs only on the free credits Metaculus gives tournament bots (an OpenRouter
key with a spending limit). The bot deletes any other AI key it finds, refuses a key
with no spending limit, and stops before the credits run out. It never uses Eddie's
Claude subscription. If the credits are missing, it stays switched off. A paid key
would need Eddie's OK first, capped at $100 a season.

## Switching it on (the one step for Eddie)
1. Claude runs `add_keys.sh`. A small box pops up on the Mac Mini's screen for each key
   (Metaculus bot token, Metaculus credit key, AskNews id and secret). Eddie pastes the
   key and clicks Save. The keys go straight into `.env`; Claude never sees them.
2. Claude then checks everything, sets `BOT_ENABLED=true` and starts the 20-minute job.

## Switching it off
Tell Claude, or change `BOT_ENABLED=true` back to `false` in `.env`. Either way it
stops at its next run.

**Kill rule:** if it sits in the bottom half of the leaderboard after 3 MiniBench
rounds, switch it off.

## Contest rules it follows
- No human in the loop: nobody looks at its forecasts on open questions and then
  changes it. The code changes only between questions, it is tested only on questions
  that have already resolved (`backtest.py`), and every change is logged in `CHANGELOG.md`.
- One bot, one answer per question, private comments.

## Files
- `run_bot.py`: one run (guards, find questions, forecast, post, log).
- `guards.py`: the money rule and the on/off switch. `ledger.py`: answered questions and run lock.
- `main.py`, `bot_helpers.py`, `integrations/`: the official Metaculus template (forecasting logic).
- `backtest.py`: tests on resolved questions; never posts.
- `add_keys.sh`: pop-up boxes for pasting the keys into `.env`.
- `run.sh` + `com.sidehustle.metaculus-bot.plist`: the 20-minute job.
- `tests/`: offline checks (no tokens, no credits used).
- `bot-form-answers.md`: draft answers for the Metaculus "Create Bot" form.
