# saadi-bot

A Telegram bot that sends a complete random Saadi poem, sourced from
[ganjoor.net](https://ganjoor.net/saadi), to a chat every 5 minutes.

It runs on GitHub Actions, so it needs no server and no machine left on.

## How it works

- `data/saadi.json` — 1,037 complete Saadi poems (ghazals, Boostan, qasidas,
  robaiyat, Golestan sections) downloaded once from the Ganjoor public API by
  `tools/build_corpus.py`. Bundling the corpus means the bot never depends on
  ganjoor.net being reachable from GitHub's runners.
- `bot.py` — picks a random poem, formats it (title, full text, Ganjoor link),
  splits anything longer than Telegram's 4096-char limit on line boundaries,
  and sends it.
- `.github/workflows/saadi-bot.yml` — a job that starts every 6 hours, sends a
  poem every 5 minutes for 5h50m, then exits. A long-lived job keeps the
  5-minute cadence accurate, which a `*/5 * * * *` cron cannot (GitHub delays
  scheduled runs).
- `.github/workflows/keepalive.yml` — an empty commit every 45 days, because
  GitHub disables scheduled workflows on public repos after 60 days of
  inactivity.

## Secrets

Set in the repository (Settings → Secrets and variables → Actions):

| Name | Value |
| --- | --- |
| `BOT_TOKEN` | Telegram bot token from @BotFather |
| `CHAT_ID` | target chat / user id |

## Manual run

Actions → **saadi-bot** → Run workflow. Or locally:

```bash
BOT_TOKEN=... CHAT_ID=... python3 bot.py --once
```

## Rebuilding the corpus

```bash
python3 tools/build_corpus.py --samples 1600
```
