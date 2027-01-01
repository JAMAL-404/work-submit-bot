# Work Submit / Task Bot by Rafsan

Telegram task-earning bot (legit tasks only — no account-creation/cookie tasks).

Main menu (6 buttons + MORE): 🎯 TASKS · 🔥 TOP / 💎 BALANCE · 🚀 WITHDRAW /
🎁 MY REFERRALS · 🦊 PROFILE / ➕ MORE (owner also 👑 ADMIN PANEL).
MORE: Submit Work, Owner, Price List, Submit Time, Requirement, Report File,
Channel, Language (English / Tiếng Việt), Back.

- Channel gate: users must join https://t.me/BETASHOP_ayp (checked with
  getChatMember — make the bot an admin of the channel; if the check cannot
  be verified, users are allowed through).
- Tasks: admin adds tasks (title / reward $ / description) in Admin Panel.
  User starts a task and submits text/file/photo; owner approves/rejects
  inline. Approve adds reward to balance + 10% referral bonus.
- Withdraw: minimum $0.50, USDT (BEP20) or bKash; amount is held, owner
  approves/rejects (reject refunds).
- Profile, referrals (invite link, 10%), daily Top 10.
- Commands: /tasks /balance /withdraw /profile /referrals /top /help /cancel
- Admin Panel: add/remove tasks, submissions, withdrawals, edit
  buttons/texts per language, total users, upload report, set balance.

## Run on Railway
1. Railway service from this GitHub repo.
2. Variables: `BOT_TOKEN` = bot token from BotFather
   (optional `OWNER_ID` = owner Telegram numeric ID).
3. Start command: `python3 bot.py`

Owner: @vlam_ayp. Send a document to the bot to set the report file.

Note: config.json (users, balances, tasks, submissions, withdrawals) is a
local file and may reset on redeploy/restart without a Railway volume.
