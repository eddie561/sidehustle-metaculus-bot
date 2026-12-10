#!/bin/bash
# Called by launchd every 20 minutes. All output goes to bot/logs/.
cd "$(dirname "$0")" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
exec uv run --locked --quiet python run_bot.py "$@"
