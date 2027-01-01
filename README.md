# Work Submit Bot by Rafsan

Telegram bot: Submit Work, Owner, Price List, Submit Time, Requirement,
Report File, Balance, Language (English / Tiếng Việt), owner Admin Panel
(edit buttons/texts per language, total users, upload report, set balance).

## Run on Railway
1. New Railway service from this GitHub repo.
2. Variables: `BOT_TOKEN` = your bot token from BotFather
   (optional `OWNER_ID` = your Telegram numeric ID).
3. Start command: `python3 bot.py`

Owner (@Regular_Facebook): tap 👑 ADMIN PANEL. Send a document to the bot
to set the report file. Users tap 📁 REPORT FILE to get it.

Note: config.json (users, balances, edited buttons/texts, report file)
is a local file and may reset on redeploy/restart without a Railway volume.
