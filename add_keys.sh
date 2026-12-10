#!/bin/bash
# Pops up a box on the Mac Mini's screen for each key bot/.env is missing. Eddie pastes
# the key and clicks Save (or Skip). Each value goes straight into bot/.env: nothing is
# printed, logged or shown to Claude. Only the key NAMES are reported at the end.
# Usage: ./add_keys.sh                 ask for every missing key
#        ./add_keys.sh METACULUS_TOKEN  ask only for the keys named (even if already set)
set -uo pipefail
cd "$(dirname "$0")"
[ -f .env ] || cp .env.example .env
chmod 600 .env

label() {
  case "$1" in
    METACULUS_TOKEN)    echo "Metaculus bot token (from the bot's page on metaculus.com)" ;;
    OPENROUTER_API_KEY) echo "The free OpenRouter key Metaculus sent you for the bot" ;;
    ASKNEWS_CLIENT_ID)  echo "AskNews Client ID (from asknews.app, API credentials)" ;;
    ASKNEWS_SECRET)     echo "AskNews Client Secret (from asknews.app, API credentials)" ;;
    ASKNEWS_API_KEY)    echo "AskNews API key (asknews.app dashboard, Create key; shown once)" ;;
    *) echo "$1" ;;
  esac
}

if [ $# -gt 0 ]; then names=("$@"); FORCE=1
else names=(METACULUS_TOKEN OPENROUTER_API_KEY ASKNEWS_API_KEY); FORCE=0; fi

for name in "${names[@]}"; do
  if [ "$FORCE" = 0 ] && grep -q "^$name=..*" .env; then echo "$name: already there"; continue; fi
  msg="$(label "$name")"
  val=$(osascript \
    -e "set t to \"$msg\" & return & return & \"Paste it below and click Save. It stays on this Mac; Claude never sees it.\"" \
    -e 'text returned of (display dialog t default answer "" with hidden answer buttons {"Skip", "Save"} default button "Save" cancel button "Skip" with title "Metaculus bot keys")' \
    2>/dev/null) || { echo "$name: skipped"; continue; }
  if [ -z "${val//[[:space:]]/}" ]; then echo "$name: left empty"; continue; fi
  KEY="$name" VAL="$val" python3 - <<'PY'
import os, re
key, val = os.environ["KEY"], os.environ["VAL"].strip()
lines = open(".env").read().splitlines()
pat = re.compile(rf"^#?\s*{re.escape(key)}=")
out, done = [], False
for ln in lines:
    if pat.match(ln) and not done:
        out.append(f"{key}={val}"); done = True
    else:
        out.append(ln)
if not done:
    out.append(f"{key}={val}")
open(".env", "w").write("\n".join(out) + "\n")
PY
  echo "$name: saved"
done
