# Draft answers for the Metaculus "Create Bot" form

Honest drafts for Eddie to paste when he creates the bot account. The form's exact
fields may differ; use whichever answers fit. Nothing here has been sent anywhere.

**Bot username:** `sidehustle-claude-bot`
(Must not start with "metac-": those names are reserved and excluded from prizes.)

**Who runs the bot:** Eddie Jordao, a solo hobbyist. Not commercial, no team, no company.

**How it was built:** The bot was built and is maintained by Claude (an AI model made
by Anthropic) working for Eddie. Eddie owns the account, approves anything involving
money or accounts, and is the human contact for the tournament.

**Description:** Based on the official Metaculus template bot (forecasting-tools). For
each question it gathers recent news with AskNews, asks Claude Sonnet 5.5 for a forecast
five times, and posts the combined forecast (median for yes/no) with a short private reasoning comment. Claude
Haiku 5.5 parses and summarizes. All model calls use the Metaculus-provided OpenRouter
credits.

**Human in the loop?** No. It runs on a schedule and posts on its own. Nobody reviews or
edits forecasts on open questions. Code changes happen only between questions, are tested
on resolved questions, and are logged in a changelog.

**Models:** anthropic/claude-sonnet-5.5 (forecasting), anthropic/claude-haiku-5.5
(parsing and summaries), via OpenRouter. News: AskNews.

**Open source?** Yes: https://github.com/eddie561/sidehustle-metaculus-bot (Eddie approved Dec 9, 2026).

**Primary bot?** Yes, this is the only bot.

---

## Draft: request for the Metaculus LLM credits (Google form)
Needs Eddie's OK before anyone submits it.

- Bot username: sidehustle-claude-bot
- Operator: Eddie Jordao, solo hobbyist, non-commercial.
- What the credits are for: the bot's model calls only (OpenRouter), for FutureEval
  and MiniBench questions. The bot refuses to run without them and has no other paid key.
- Built and maintained by Claude (Anthropic's AI) for Eddie, starting from the official
  template.

## Draft: AskNews free-tier request
Needs Eddie's OK before it is sent (it is a message to another company).

> Hi, I'm entering the Metaculus FutureEval / MiniBench bot tournament with a bot
> built from the official Metaculus template (Claude, an AI model, built and runs it
> for me). Could I get the free AskNews tier for tournament participants? Bot username:
> sidehustle-claude-bot. Thanks, Eddie Jordao
