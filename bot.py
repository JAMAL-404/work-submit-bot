#!/usr/bin/env python3
"""Work Submit / Task Bot by Rafsan. Stdlib only. Token from BOT_TOKEN env.
Health server on PORT. Railway-ready: python3 bot.py
Main menu: 6 buttons + MORE. Tasks, balance, withdraw, referrals, profile,
top, channel-join gate. Config in config.json (may reset on redeploy
without a Railway volume). No account-creation/cookie tasks.
"""
import os, json, time, threading, urllib.request, html
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("BOT_TOKEN", "")
PORT = int(os.environ.get("PORT", "10000"))
OWNER_USERNAMES = {"vlam_ayp", "regular_facebook"}
OWNER_ID_ENV = os.environ.get("OWNER_ID", "").strip()
CHANNEL = "@BETASHOP_ayp"
CHANNEL_URL = "https://t.me/BETASHOP_ayp"
MIN_WITHDRAW = 0.50
CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
BOT_USERNAME = None

KEYS = ["tasks", "top", "balance", "withdraw", "referrals", "profile", "more",
        "submit", "owner", "price", "time", "requirement", "report", "channel", "language", "back"]
# Premium iOS-glass inspired labels (Telegram buttons cannot be glass,
# so the look comes from clean emoji framing + styled cards in messages)
DEFAULT_BUTTONS = {
    "en": {"tasks": "✨🎯 TASKS", "top": "🫧🔥 TOP", "balance": "💎✨ BALANCE",
           "withdraw": "🚀💸 WITHDRAW", "referrals": "🎁✨ REFERRALS", "profile": "🦊💠 PROFILE",
           "more": "🫧➕ MORE", "submit": "📤✨ SUBMIT WORK", "owner": "💠 OWNER",
           "price": "🏷️💰 PRICE LIST", "time": "⏰✨ SUBMIT TIME", "requirement": "📋💠 REQUIREMENT",
           "report": "🗂️📁 REPORT FILE", "channel": "📣🚀 CHANNEL", "language": "🌐✨ LANGUAGE",
           "back": "↩️ BACK"},
    "vi": {"tasks": "✨🎯 NHIỆM VỤ", "top": "🫧🔥 TOP", "balance": "💎✨ SỐ DƯ",
           "withdraw": "🚀💸 RÚT TIỀN", "referrals": "🎁✨ GIỚI THIỆU", "profile": "🦊💠 HỒ SƠ",
           "more": "🫧➕ THÊM", "submit": "📤✨ GỬI CÔNG VIỆC", "owner": "💠 CHỦ SỞ HỮU",
           "price": "🏷️💰 BẢNG GIÁ", "time": "⏰✨ THỜI GIAN GỬI", "requirement": "📋💠 YÊU CẦU",
           "report": "🗂️📁 FILE BÁO CÁO", "channel": "📣🚀 KÊNH", "language": "🌐✨ NGÔN NGỮ",
           "back": "↩️ QUAY LẠI"},
}
OLD_BUTTON_LABELS = {
    "🎯 TASKS","🔥 TOP","💎 BALANCE","🚀 WITHDRAW","🎁 MY REFERRALS","🦊 PROFILE",
    "➕ MORE","📤 SUBMIT WORK","💎 OWNER","💰 PRICE LIST","🕐 SUBMIT TIME",
    "📋 REQUIREMENT","📁 REPORT FILE","🚀 CHANNEL","🌐 LANGUAGE","🔙 BACK",
    "🎯 NHIỆM VỤ","💎 SỐ DƯ","🚀 RÚT TIỀN","🎁 GIỚI THIỆU","🦊 HỒ SƠ","➕ THÊM",
    "📤 GỬI CÔNG VIỆC","💎 CHỦ SỞ HỮU","💰 BẢNG GIÁ","🕐 THỜI GIAN GỬI",
    "📋 YÊU CẦU","📁 FILE BÁO CÁO","🚀 KÊNH","🌐 NGÔN NGỮ","🔙 QUAY LẠI",
    "💵 BALANCE","💵 SỐ DƯ"}
DIV = "🫧✨━━━━━━━━━━━━✨🫧"
DEFAULT_TEXTS = {
    "en": {
        "welcome": DIV + "\n👋 𝗪𝗘𝗟𝗖𝗢𝗠𝗘 ✨\n💎 Earn by completing tasks\n🫧 Choose an option below 👇\n" + DIV,
        "submit": "📤✨ 𝗦𝗨𝗕𝗠𝗜𝗧 𝗪𝗢𝗥𝗞\n" + DIV + "\nSend your work now\n📝 Text · 🗂️ File · 🖼️ Photo",
        "owner": "💠 𝗢𝗪𝗡𝗘𝗥\n" + DIV + "\n👑 @vlam_ayp",
        "channel": "📣🚀 𝗖𝗛𝗔𝗡𝗡𝗘𝗟\n" + DIV + "\nhttps://t.me/BETASHOP_ayp",
        "price": "🏷️💰 𝗣𝗥𝗜𝗖𝗘 𝗟𝗜𝗦𝗧\n" + DIV + "\nContact owner for prices 💠",
        "time": "⏰✨ 𝗦𝗨𝗕𝗠𝗜𝗧 𝗧𝗜𝗠𝗘\n" + DIV + "\nContact owner for submit time 💠",
        "requirement": "📋💠 𝗥𝗘𝗤𝗨𝗜𝗥𝗘𝗠𝗘𝗡𝗧\n" + DIV + "\nContact owner for requirements 💠",
        "report": "🗂️📁 𝗥𝗘𝗣𝗢𝗥𝗧 𝗙𝗜𝗟𝗘 ✨",
        "balance": "💎✨ 𝗕𝗔𝗟𝗔𝗡𝗖𝗘\n" + DIV + "\n💰 ${balance}",
        "submitted": "✅✨ 𝗦𝗨𝗕𝗠𝗜𝗧𝗧𝗘𝗗!\n" + DIV + "\n🫧 Thank you — owner will check it.",
        "no_report": "🗂️ No report file yet.",
        "choose_lang": "🌐✨ Choose language / Chọn ngôn ngữ:",
        "lang_set": "✅✨ Language: English",
        "help": "💬✨ 𝗛𝗢𝗪 𝗜𝗧 𝗪𝗢𝗥𝗞𝗦\n" + DIV + "\n🎯 Tasks: pick a task, tap Start, send your work (text/file/photo). Owner approves → reward added to balance.\n🎁 Referrals: you get 10% of each approved task your friends complete.\n🚀 Withdraw: minimum $0.50, USDT (BEP20) or bKash.\n/cancel stops the current step.",
    },
    "vi": {
        "welcome": DIV + "\n👋 𝗖𝗛𝗔̀𝗢 𝗠𝗨̛̀𝗡𝗚 ✨\n💎 Hoàn thành nhiệm vụ để kiếm tiền\n🫧 Hãy chọn bên dưới 👇\n" + DIV,
        "submit": "📤✨ 𝗚𝗨̛̉𝗜 𝗖𝗢̂𝗡𝗚 𝗩𝗜𝗘̣̂𝗖\n" + DIV + "\nHãy gửi công việc ngay\n📝 Văn bản · 🗂️ File · 🖼️ Ảnh",
        "owner": "💠 𝗖𝗛𝗨̉ 𝗦𝗢̛̉ 𝗛𝗨̛̃𝗨\n" + DIV + "\n👑 @vlam_ayp",
        "channel": "📣🚀 𝗞𝗘̂𝗡𝗛\n" + DIV + "\nhttps://t.me/BETASHOP_ayp",
        "price": "🏷️💰 𝗕𝗔̉𝗡𝗚 𝗚𝗜𝗔́\n" + DIV + "\nLiên hệ chủ sở hữu để biết giá 💠",
        "time": "⏰✨ 𝗧𝗛𝗢̛̀𝗜 𝗚𝗜𝗔𝗡 𝗚𝗨̛̉𝗜\n" + DIV + "\nLiên hệ chủ sở hữu để biết thời gian gửi 💠",
        "requirement": "📋💠 𝗬𝗘̂𝗨 𝗖𝗔̂̀𝗨\n" + DIV + "\nLiên hệ chủ sở hữu để biết yêu cầu 💠",
        "report": "🗂️📁 𝗙𝗜𝗟𝗘 𝗕𝗔́𝗢 𝗖𝗔́𝗢 ✨",
        "balance": "💎✨ 𝗦𝗢̂́ 𝗗𝗨̛\n" + DIV + "\n💰 ${balance}",
        "submitted": "✅✨ 𝗗̄𝗔̃ 𝗚𝗨̛̉𝗜!\n" + DIV + "\n🫧 Cảm ơn bạn — chủ sở hữu sẽ kiểm tra.",
        "no_report": "🗂️ Chưa có file báo cáo.",
        "choose_lang": "🌐✨ Choose language / Chọn ngôn ngữ:",
        "lang_set": "✅✨ Ngôn ngữ: Tiếng Việt",
        "help": "💬✨ 𝗖𝗔́𝗖𝗛 𝗛𝗢𝗔̣𝗧 𝗗̄𝗢̣̂𝗡𝗚\n" + DIV + "\n🎯 Nhiệm vụ: chọn nhiệm vụ, bấm Bắt đầu, gửi công việc. Chủ sở hữu duyệt → tiền cộng vào số dư.\n🎁 Giới thiệu: bạn nhận 10% mỗi nhiệm vụ bạn bè hoàn thành.\n🚀 Rút tiền: tối thiểu $0.50, USDT (BEP20) hoặc bKash.\n/cancel để hủy.",
    },
}
OLD_TEXT_SNIPPETS = ("👋 Welcome!", "👋 Chào mừng bạn!", "📤 Send your work now",
    "📤 Hãy gửi công việc", "💎 Owner:", "💎 Chủ sở hữu:", "🚀 Channel:",
    "🚀 Kênh:", "💰 PRICE LIST", "💰 BẢNG GIÁ", "🕐 SUBMIT TIME",
    "🕐 THỜI GIAN GỬI", "📋 REQUIREMENT", "📋 YÊU CẦU", "📁 REPORT FILE",
    "📁 FILE BÁO CÁO", "💎 Your balance:", "💎 Số dư của bạn:",
    "✅ Work submitted!", "✅ Đã gửi công việc!", "📁 No report file yet.",
    "📁 Chưa có file báo cáo.", "ℹ️ How it works", "ℹ️ Cách hoạt động")
ADMIN = {"panel": "👑✨ ADMIN PANEL", "edit_buttons": "✏️💠 EDIT BUTTONS",
         "edit_texts": "📝✨ EDIT TEXTS", "users": "👥💎 TOTAL USERS",
         "upload": "🗂️📁 UPLOAD REPORT", "set_balance": "💵✨ SET BALANCE", "back": "↩️ BACK",
         "submissions": "📥✨ SUBMISSIONS", "add_task": "➕🎯 ADD TASK",
         "tasks_list": "📋💠 TASKS LIST", "withdrawals": "🚀💸 WITHDRAWALS"}
ADMIN_OLD = {"👑 ADMIN PANEL": "panel", "✏️ EDIT BUTTONS": "edit_buttons",
             "📝 EDIT TEXTS": "edit_texts", "👥 TOTAL USERS": "users",
             "📁 UPLOAD REPORT": "upload", "💵 SET BALANCE": "set_balance",
             "📥 SUBMISSIONS": "submissions", "➕ ADD TASK": "add_task",
             "📋 TASKS LIST": "tasks_list", "🚀 WITHDRAWALS": "withdrawals"}
STATE = {}

def load_cfg():
    try: cfg = json.load(open(CFG_FILE))
    except Exception: cfg = {}
    cfg.setdefault("buttons", {}); cfg.setdefault("texts", {})
    for lang in ("en", "vi"):
        b = dict(DEFAULT_BUTTONS[lang]); b.update(cfg["buttons"].get(lang) or {})
        # migrate untouched old labels to premium style; owner edits are kept
        for k in KEYS:
            if b.get(k) in OLD_BUTTON_LABELS:
                b[k] = DEFAULT_BUTTONS[lang][k]
        cfg["buttons"][lang] = b
        t = dict(DEFAULT_TEXTS[lang]); t.update(cfg["texts"].get(lang) or {})
        for k in list(t):
            if any(t[k].startswith(sn) for sn in OLD_TEXT_SNIPPETS):
                t[k] = DEFAULT_TEXTS[lang][k]
        if "Regular_Facebook" in t.get("owner", ""):
            t["owner"] = t["owner"].replace("@Regular_Facebook", "@vlam_ayp")
        if "EarningByRafsan" in t.get("channel", ""):
            t["channel"] = t["channel"].replace("https://t.me/EarningByRafsan", CHANNEL_URL)
        cfg["texts"][lang] = t
    for k, v in [("users", {}), ("balances", {}), ("stats", {}), ("tasks", []),
                 ("submissions", []), ("withdrawals", []),
                 ("report_file_id", None), ("owner_chat_id", None)]:
        cfg.setdefault(k, v)
    return cfg

def save_cfg(cfg):
    try: json.dump(cfg, open(CFG_FILE, "w"), indent=1, ensure_ascii=False)
    except Exception as e: print("config error:", e)

def tg(method, payload):
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=35) as r:
        return json.loads(r.read().decode())

def safe(method, payload):
    try: return tg(method, payload)
    except Exception as e: print(method, "error:", e); return None

def bot_username():
    global BOT_USERNAME
    if BOT_USERNAME: return BOT_USERNAME
    r = safe("getMe", {})
    BOT_USERNAME = ((r or {}).get("result") or {}).get("username") or "YOUR_BOT"
    return BOT_USERNAME

def animated_send(chat_id, text, reply_markup=None, mid="🫧✨ Opening..."):
    safe("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    loading = {"chat_id": chat_id, "text": "🫧✨ Loading..."}
    inline = None
    if reply_markup:
        if "inline_keyboard" in reply_markup: inline = reply_markup
        else: loading["reply_markup"] = reply_markup
    sent = safe("sendMessage", loading)
    msg_id = ((sent or {}).get("result") or {}).get("message_id")
    if not msg_id:
        p = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
        if reply_markup: p["reply_markup"] = reply_markup
        return safe("sendMessage", p)
    time.sleep(0.35)
    safe("editMessageText", {"chat_id": chat_id, "message_id": msg_id, "text": mid})
    time.sleep(0.35)
    edit = {"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "HTML"}
    if inline: edit["reply_markup"] = inline
    if safe("editMessageText", edit) is None:
        p = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
        if reply_markup: p["reply_markup"] = reply_markup
        return safe("sendMessage", p)
    return sent

def is_owner(user):
    if not user: return False
    if (user.get("username") or "").lower() in OWNER_USERNAMES: return True
    return bool(OWNER_ID_ENV and str(user.get("id")) == OWNER_ID_ENV)

def lang_of(cfg, user):
    return (cfg["users"].get(str((user or {}).get("id"))) or {}).get("lang", "en")

def money(v):
    return f"{float(v or 0):.2f}"

def balance_of(cfg, uid):
    return float(cfg["balances"].get(str(uid), 0) or 0)

def add_balance(cfg, uid, amt):
    uid = str(uid)
    cfg["balances"][uid] = round(balance_of(cfg, uid) + float(amt), 4)

def stats_of(cfg, uid):
    return cfg["stats"].setdefault(str(uid), {"earned": 0, "withdrawn": 0, "ref_earned": 0})

def now_str():
    return time.strftime("%d %b %Y %I:%M %p", time.gmtime(time.time() + 6 * 3600))

def record_user(cfg, user, chat_id, ref_by=None):
    uid = str(user.get("id")); old = cfg["users"].get(uid) or {}
    is_new = uid not in cfg["users"]
    rec = {"name": user.get("first_name", "") or old.get("name", ""),
           "username": user.get("username", "") or old.get("username", ""),
           "lang": old.get("lang", "en"),
           "joined": old.get("joined") or time.strftime("%d %b %Y", time.gmtime(time.time() + 6 * 3600)),
           "ref_by": old.get("ref_by")}
    if is_new and ref_by and str(ref_by) != uid and str(ref_by) in cfg["users"]:
        rec["ref_by"] = str(ref_by)
    cfg["users"][uid] = rec
    if is_owner(user): cfg["owner_chat_id"] = chat_id
    save_cfg(cfg)
    return is_new

def menu_keyboard(cfg, user):
    b = cfg["buttons"][lang_of(cfg, user)]
    def btn(k, style): return {"text": b[k], "style": style}
    rows = [[btn("tasks", "success"), btn("top", "danger")],
            [btn("balance", "primary"), btn("withdraw", "success")],
            [btn("referrals", "danger"), btn("profile", "primary")],
            [btn("more", "primary")]]
    if is_owner(user):
        rows.append([{"text": ADMIN["panel"], "style": "primary"}])
    return {"keyboard": rows, "resize_keyboard": True, "is_persistent": True}

def more_keyboard(cfg, user):
    b = cfg["buttons"][lang_of(cfg, user)]
    def btn(k, style): return {"text": b[k], "style": style}
    rows = [[btn("submit", "success")],
            [btn("owner", "primary"), btn("price", "danger")],
            [btn("time", "primary"), btn("requirement", "danger")],
            [btn("report", "primary"), btn("channel", "success")],
            [btn("language", "primary"), btn("back", "danger")]]
    if is_owner(user):
        rows.append([{"text": ADMIN["panel"], "style": "primary"}])
    return {"keyboard": rows, "resize_keyboard": True, "is_persistent": True}

def admin_keyboard():
    return {"keyboard": [
        [{"text": ADMIN["add_task"], "style": "success"},
         {"text": ADMIN["tasks_list"], "style": "primary"}],
        [{"text": ADMIN["submissions"], "style": "success"},
         {"text": ADMIN["withdrawals"], "style": "danger"}],
        [{"text": ADMIN["edit_buttons"], "style": "success"},
         {"text": ADMIN["edit_texts"], "style": "danger"}],
        [{"text": ADMIN["users"], "style": "primary"},
         {"text": ADMIN["upload"], "style": "danger"}],
        [{"text": ADMIN["set_balance"], "style": "primary"},
         {"text": ADMIN["back"], "style": "success"}]],
        "resize_keyboard": True, "is_persistent": True}

def esc(s): return html.escape(str(s))

def owner_chat(cfg):
    return int(OWNER_ID_ENV) if OWNER_ID_ENV else cfg.get("owner_chat_id")

# ---- channel gate ----
def is_member(user):
    if is_owner(user): return True
    r = safe("getChatMember", {"chat_id": CHANNEL, "user_id": user.get("id")})
    if not r or not r.get("ok"):
        return True  # cannot verify (bot not channel admin) -> allow
    status = (r.get("result") or {}).get("status")
    return status in ("member", "administrator", "creator", "restricted")

def gate_keyboard():
    return {"inline_keyboard": [
        [{"text": f"📣✨ Subscribe to channel ({CHANNEL})", "url": CHANNEL_URL, "style": "primary"}],
        [{"text": "✅🫧 Check subscription", "callback_data": "checksub", "style": "success"}]]}

def send_gate(chat_id):
    animated_send(chat_id,
        "📣✨ <b>Join our channel first</b>\n" + DIV + "\n"
        "🫧 Please subscribe to our channel(s) first. Join every channel below, "
        "then tap ✅ Check subscription.",
        reply_markup=gate_keyboard(), mid="📢 ...")

# ---- submissions / tasks ----
def submission_of(msg):
    for kind in ("document", "photo", "video", "audio", "voice", "animation", "sticker"):
        if msg.get(kind):
            v = msg[kind]
            fid = v[-1]["file_id"] if kind == "photo" else v.get("file_id")
            return kind, fid
    return "text", None

def handle_submit(cfg, user, chat_id, msg, task=None):
    lang = lang_of(cfg, user); oc = owner_chat(cfg)
    kind, fid = submission_of(msg)
    sub = {"id": (cfg["submissions"][-1]["id"] + 1 if cfg["submissions"] else 1),
           "uid": str(user.get("id")), "name": user.get("first_name", ""),
           "username": user.get("username", ""), "type": kind, "file_id": fid,
           "text": msg.get("text") or msg.get("caption") or "",
           "time": now_str(), "ts": time.time(),
           "task_id": task["id"] if task else None,
           "task_title": task["title"] if task else None,
           "reward": task["reward"] if task else 0,
           "status": "pending" if task else "received"}
    cfg["submissions"].append(sub); cfg["submissions"] = cfg["submissions"][-500:]
    save_cfg(cfg)
    if oc:
        un = user.get("username")
        head = (f"📥 <b>New {'task ' if task else ''}submission #{sub['id']} ({kind})</b>\n"
                f"{esc(user.get('first_name',''))} {('@'+esc(un)) if un else ''}\n"
                f"UID: <code>{user.get('id')}</code> · {sub['time']}")
        if task:
            head += (f"\n🎯 Task: {esc(task['title'])} · Reward: ${money(task['reward'])}")
        payload = {"chat_id": oc, "parse_mode": "HTML", "text": head}
        if task:
            payload["reply_markup"] = {"inline_keyboard": [[
                {"text": "✅✨ APPROVE", "callback_data": f"tsub:approve:{sub['id']}", "style": "success"},
                {"text": "❌ REJECT", "callback_data": f"tsub:reject:{sub['id']}", "style": "danger"}]]}
        safe("sendMessage", payload)
        safe("forwardMessage", {"chat_id": oc, "from_chat_id": chat_id,
                                "message_id": msg["message_id"]})
    animated_send(chat_id, esc(cfg["texts"][lang]["submitted"]),
                  reply_markup=menu_keyboard(cfg, user), mid="📤 Sending...")

def send_submission(chat_id, sub):
    un = sub.get("username")
    head = (f"📥 <b>Submission #{sub['id']} ({sub['type']})</b>\n{esc(sub.get('name',''))} "
            f"{('@'+esc(un)) if un else ''}\nUID: <code>{sub['uid']}</code> · {sub.get('time','')}"
            f"\nStatus: {esc(sub.get('status',''))}"
            + (f"\n🎯 {esc(sub.get('task_title'))} · ${money(sub.get('reward'))}" if sub.get("task_id") else ""))
    payload = {"chat_id": chat_id, "parse_mode": "HTML", "text": head,
               "reply_markup": admin_keyboard()}
    if sub.get("status") == "pending" and sub.get("task_id"):
        payload["reply_markup"] = {"inline_keyboard": [[
            {"text": "✅✨ APPROVE", "callback_data": f"tsub:approve:{sub['id']}", "style": "success"},
            {"text": "❌ REJECT", "callback_data": f"tsub:reject:{sub['id']}", "style": "danger"}]]}
    safe("sendMessage", payload)
    fid, t = sub.get("file_id"), sub.get("type")
    if fid and t in ("document", "photo", "video", "audio", "voice", "animation", "sticker"):
        method = {"document": "sendDocument", "photo": "sendPhoto", "video": "sendVideo",
                  "audio": "sendAudio", "voice": "sendVoice", "animation": "sendAnimation",
                  "sticker": "sendSticker"}[t]
        payload = {"chat_id": chat_id, t: fid}
        if sub.get("text") and t != "sticker": payload["caption"] = sub["text"][:1000]
        safe(method, payload)
    elif sub.get("text"):
        safe("sendMessage", {"chat_id": chat_id, "text": sub["text"]})

def show_tasks(cfg, user, chat_id):
    active = [t for t in cfg["tasks"] if t.get("active", True)]
    if not active:
        animated_send(chat_id, "✨🎯 <b>TASKS</b>\n" + DIV + "\n🫧 No tasks available right now.",
                      reply_markup=menu_keyboard(cfg, user), mid="🎯 Checking..."); return
    rows = [[{"text": f"✨🎯 {t['title']} · ${money(t['reward'])}",
              "callback_data": f"task:{t['id']}", "style": "success"}] for t in active]
    rows.append([{"text": "↩️ Cancel", "callback_data": "cancelcb", "style": "danger"}])
    animated_send(chat_id, "✨🎯 <b>TASKS</b>\n" + DIV + "\n👇 Please select a task:",
                  reply_markup={"inline_keyboard": rows}, mid="🎯 Checking...")

def show_balance(cfg, user, chat_id):
    lang = lang_of(cfg, user)
    t = cfg["texts"][lang]["balance"]
    bal = money(balance_of(cfg, user.get("id")))
    t = t.replace("{balance}", bal) if "{balance}" in t else f"{t}\n💎 ${bal}"
    card = ("╭─ 🫧💎✨ <b>BALANCE</b>\n│ " + esc(t).replace("\n", "\n│ ")
            + "\n╰─ " + DIV)
    animated_send(chat_id, card, reply_markup=menu_keyboard(cfg, user), mid="💎✨ Checking...")

def show_withdraw(cfg, user, chat_id):
    bal = balance_of(cfg, user.get("id"))
    rows = [[{"text": "💵✨ USDT (BEP20)", "callback_data": "wd:usdt", "style": "success"},
             {"text": "📱💠 bKash", "callback_data": "wd:bkash", "style": "primary"}],
            [{"text": "↩️ Cancel", "callback_data": "cancelcb", "style": "danger"}]]
    animated_send(chat_id,
        f"╭─ 🫧🚀💸 <b>WITHDRAW</b>\n│ 💎 Balance: <b>${money(bal)}</b>\n"
        f"│ 📉 Minimum: ${money(MIN_WITHDRAW)}\n╰─ " + DIV + "\n📥 Choose withdraw method:",
        reply_markup={"inline_keyboard": rows}, mid="🚀 Opening...")

def show_profile(cfg, user, chat_id):
    uid = str(user.get("id")); rec = cfg["users"].get(uid) or {}
    subs = [s for s in cfg["submissions"] if s.get("uid") == uid and s.get("task_id")]
    st = stats_of(cfg, uid)
    un = user.get("username")
    lines = ["╭─ 🫧🦊💠 <b>PROFILE</b> ✨",
             f"│ 🆔 ID: <code>{uid}</code>",
             f"│ 👤 Name: <b>{esc(user.get('first_name',''))}</b> {('@'+esc(un)) if un else ''}",
             f"│ 📅 Joined: {esc(rec.get('joined',''))}",
             "│ " + DIV,
             f"│ ✅ Completed: {sum(1 for s in subs if s.get('status')=='approved')}",
             f"│ ⏳ Pending: {sum(1 for s in subs if s.get('status')=='pending')}",
             f"│ ❌ Rejected: {sum(1 for s in subs if s.get('status')=='rejected')}",
             f"│ 💰 Total earned: <b>${money(st.get('earned'))}</b>",
             f"│ 🚀 Withdrawn: ${money(st.get('withdrawn'))}",
             f"╰─ 💎 Available: <b>${money(balance_of(cfg, uid))}</b> ✨"]
    animated_send(chat_id, "\n".join(lines), reply_markup=menu_keyboard(cfg, user),
                  mid="🦊 Opening...")

def show_referrals(cfg, user, chat_id):
    uid = str(user.get("id"))
    invited = [u for u in cfg["users"].values() if u.get("ref_by") == uid]
    active_uids = {s["uid"] for s in cfg["submissions"]
                   if s.get("status") == "approved" and s.get("task_id")}
    active = sum(1 for u_id, u in cfg["users"].items()
                 if u.get("ref_by") == uid and u_id in active_uids)
    link = f"https://t.me/{bot_username()}?start=ref_{uid}"
    st = stats_of(cfg, uid)
    text = (f"╭─ 🫧🎁✨ <b>REFERRALS</b>\n│ 🔗 Invite link:\n│ <code>{esc(link)}</code>\n│ "
            + DIV + f"\n│ 👥 Invited: {len(invited)}\n│ ✅ Active: {active}\n"
            f"│ 💰 Earned: <b>${money(st.get('ref_earned'))}</b>\n╰─ ✨ You get 10% of each "
            "approved task your friends complete.")
    rows = [[{"text": "🔗✨ Share link",
              "url": f"https://t.me/share/url?url={link}", "style": "primary"}]]
    animated_send(chat_id, text, reply_markup={"inline_keyboard": rows}, mid="🎁 Opening...")

def show_top(cfg, user, chat_id):
    cutoff = time.time() - 24 * 3600
    totals = {}
    for s in cfg["submissions"]:
        if s.get("status") == "approved" and s.get("task_id") and s.get("ts", 0) >= cutoff:
            e = totals.setdefault(s["uid"], {"name": s.get("name", ""), "count": 0, "reward": 0})
            e["count"] += 1; e["reward"] += float(s.get("reward") or 0)
    ranked = sorted(totals.items(), key=lambda kv: -kv[1]["reward"])[:10]
    lines = ["╭─ 🫧🏆✨ <b>DAILY TOP</b>", "│ Top 10 task completers · last 24 hours", "│ " + DIV]
    if not ranked:
        lines.append("╰─ 🫧 No approved tasks yet today. Complete a task to get on the leaderboard.")
    for i, (uid, e) in enumerate(ranked, 1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, "✨")
        lines.append(f"│ {medal} {i}. <b>{esc(e['name'])}</b> · {e['count']} task(s) · ${money(e['reward'])}")
    animated_send(chat_id, "\n".join(lines), reply_markup=menu_keyboard(cfg, user),
                  mid="🔥 Checking...")

def lang_choice_keyboard():
    return {"inline_keyboard": [[
        {"text": "🇻🇳✨ TIẾNG VIỆT", "callback_data": "lang:vi", "style": "success"},
        {"text": "🇬🇧✨ ENGLISH", "callback_data": "lang:en", "style": "primary"}]]}

def edit_list_keyboard(kind, lang):
    items = KEYS if kind == "btn" else list(DEFAULT_TEXTS["en"].keys())
    rows, row = [], []
    for k in items:
        row.append({"text": k.upper(), "callback_data": f"{kind}:{lang}:{k}",
                    "style": "primary" if len(row) % 2 == 0 else "danger"})
        if len(row) == 2: rows.append(row); row = []
    if row: rows.append(row)
    return {"inline_keyboard": rows}

def lang_pick_keyboard(kind):
    return {"inline_keyboard": [[
        {"text": "🇬🇧✨ ENGLISH", "callback_data": f"pick:{kind}:en", "style": "primary"},
        {"text": "🇻🇳✨ TIẾNG VIỆT", "callback_data": f"pick:{kind}:vi", "style": "success"}]]}

def notify_user(cfg, uid, text):
    try: safe("sendMessage", {"chat_id": int(uid), "parse_mode": "HTML", "text": text})
    except Exception: pass

def decide_task_sub(cfg, chat_id, sid, approve):
    sub = next((x for x in cfg["submissions"] if x["id"] == sid), None)
    if not sub or sub.get("status") != "pending":
        safe("sendMessage", {"chat_id": chat_id, "text": "⚠️ Already decided / not found.",
             "reply_markup": admin_keyboard()}); return
    sub["status"] = "approved" if approve else "rejected"
    sub["decided_ts"] = time.time()
    if approve:
        reward = float(sub.get("reward") or 0)
        add_balance(cfg, sub["uid"], reward)
        stats_of(cfg, sub["uid"])["earned"] = round(
            float(stats_of(cfg, sub["uid"]).get("earned") or 0) + reward, 4)
        ref_by = (cfg["users"].get(sub["uid"]) or {}).get("ref_by")
        if ref_by and ref_by != sub["uid"]:
            bonus = round(reward * 0.10, 4)
            add_balance(cfg, ref_by, bonus)
            stats_of(cfg, ref_by)["ref_earned"] = round(
                float(stats_of(cfg, ref_by).get("ref_earned") or 0) + bonus, 4)
            notify_user(cfg, ref_by,
                f"🎁 Referral bonus: <b>${money(bonus)}</b> (10% of ${money(reward)}) added to your balance.")
        save_cfg(cfg)
        notify_user(cfg, sub["uid"],
            f"✅ Your task submission #{sid} was <b>approved</b>!\n"
            f"💰 Reward: <b>${money(reward)}</b> added to your balance.")
        safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
             "text": f"✅ Approved #{sid} · ${money(reward)} paid to UID <code>{sub['uid']}</code>",
             "reply_markup": admin_keyboard()})
    else:
        save_cfg(cfg)
        notify_user(cfg, sub["uid"],
            f"❌ Your task submission #{sid} was <b>rejected</b>. Please check the task requirements and try again.")
        safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
             "text": f"❌ Rejected #{sid} · UID <code>{sub['uid']}</code>",
             "reply_markup": admin_keyboard()})

def decide_withdrawal(cfg, chat_id, wid, approve):
    w = next((x for x in cfg["withdrawals"] if x["id"] == wid), None)
    if not w or w.get("status") != "pending":
        safe("sendMessage", {"chat_id": chat_id, "text": "⚠️ Already decided / not found.",
             "reply_markup": admin_keyboard()}); return
    amt = float(w["amount"])
    if approve:
        w["status"] = "approved"
        stats_of(cfg, w["uid"])["withdrawn"] = round(
            float(stats_of(cfg, w["uid"]).get("withdrawn") or 0) + amt, 4)
        save_cfg(cfg)
        notify_user(cfg, w["uid"],
            f"✅ Withdrawal #{wid} <b>approved</b>: <b>${money(amt)}</b> via {esc(w['method'])} "
            f"to <code>{esc(w['address'])}</code>")
        safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
             "text": f"✅ Withdrawal #{wid} approved · ${money(amt)} · {esc(w['method'])} · "
                     f"<code>{esc(w['address'])}</code> · UID <code>{w['uid']}</code>",
             "reply_markup": admin_keyboard()})
    else:
        w["status"] = "rejected"
        add_balance(cfg, w["uid"], amt)  # refund held amount
        save_cfg(cfg)
        notify_user(cfg, w["uid"],
            f"❌ Withdrawal #{wid} was <b>rejected</b>. ${money(amt)} returned to your balance.")
        safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
             "text": f"❌ Withdrawal #{wid} rejected · ${money(amt)} refunded · UID <code>{w['uid']}</code>",
             "reply_markup": admin_keyboard()})

def handle_callback(cfg, cb):
    user = cb.get("from") or {}; chat_id = cb["message"]["chat"]["id"]
    data = cb.get("data") or ""
    record_user(cfg, user, chat_id)
    lang = lang_of(cfg, user)
    if data == "checksub":
        if is_member(user):
            safe("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "✅ Subscribed!"})
            animated_send(chat_id, esc(cfg["texts"][lang]["welcome"]),
                          reply_markup=menu_keyboard(cfg, user), mid="👋 ...")
        else:
            safe("answerCallbackQuery", {"callback_query_id": cb["id"], "show_alert": True,
                 "text": "❌ You haven't joined all required channels yet."})
        return
    safe("answerCallbackQuery", {"callback_query_id": cb["id"]})
    if data == "cancelcb":
        STATE.pop(chat_id, None)
        animated_send(chat_id, "❌ Cancelled", reply_markup=menu_keyboard(cfg, user), mid="❌ ...")
        return
    if data.startswith("lang:"):
        lang = data.split(":")[1]
        cfg["users"][str(user.get("id"))]["lang"] = lang; save_cfg(cfg)
        animated_send(chat_id, esc(cfg["texts"][lang]["lang_set"]) + "\n" +
                      esc(cfg["texts"][lang]["welcome"]),
                      reply_markup=menu_keyboard(cfg, user), mid="🌐 ...")
        return
    if not is_member(user):
        send_gate(chat_id); return
    if data.startswith("task:"):
        tid = int(data.split(":")[1])
        task = next((t for t in cfg["tasks"] if t["id"] == tid and t.get("active", True)), None)
        if not task:
            animated_send(chat_id, "🎯 Task not available.", reply_markup=menu_keyboard(cfg, user),
                          mid="🎯 ..."); return
        rows = [[{"text": "▶️✨ Start task", "callback_data": f"taskstart:{tid}", "style": "success"},
                 {"text": "↩️ Cancel", "callback_data": "cancelcb", "style": "danger"}]]
        animated_send(chat_id,
            f"🎯 <b>{esc(task['title'])}</b>\n💰 Reward: <b>${money(task['reward'])}</b>\n\n"
            f"{esc(task.get('desc',''))}",
            reply_markup={"inline_keyboard": rows}, mid="🎯 Opening...")
        return
    if data.startswith("taskstart:"):
        tid = int(data.split(":")[1])
        task = next((t for t in cfg["tasks"] if t["id"] == tid and t.get("active", True)), None)
        if not task:
            animated_send(chat_id, "🎯 Task not available.", reply_markup=menu_keyboard(cfg, user),
                          mid="🎯 ..."); return
        STATE[chat_id] = {"flow": "task_submit", "task_id": tid}
        animated_send(chat_id,
            f"▶️ <b>{esc(task['title'])}</b>\nSend your work now (text, file or photo). /cancel to stop.",
            reply_markup=menu_keyboard(cfg, user), mid="▶️ ...")
        return
    if data.startswith("wd:"):
        method = "USDT (BEP20)" if data == "wd:usdt" else "bKash"
        STATE[chat_id] = {"flow": "wd_amount", "method": method}
        animated_send(chat_id,
            f"🚀 {esc(method)}\n💰 Balance: ${money(balance_of(cfg, user.get('id')))} · "
            f"Minimum: ${money(MIN_WITHDRAW)}\n\nSend amount in $ (example: 1.50). /cancel to stop.",
            reply_markup=menu_keyboard(cfg, user), mid="🚀 ...")
        return
    if not is_owner(user): return
    if data.startswith("tsub:"):
        _, action, sid = data.split(":")
        decide_task_sub(cfg, chat_id, int(sid), action == "approve"); return
    if data.startswith("wdreq:"):
        _, action, wid = data.split(":")
        decide_withdrawal(cfg, chat_id, int(wid), action == "approve"); return
    if data.startswith("deltask:"):
        tid = int(data.split(":")[1])
        for t in cfg["tasks"]:
            if t["id"] == tid: t["active"] = False
        save_cfg(cfg)
        animated_send(chat_id, f"🗑 Task #{tid} removed.", reply_markup=admin_keyboard(),
                      mid="🗑 ..."); return
    if data.startswith("view:"):
        sid = int(data.split(":")[1])
        sub = next((x for x in cfg["submissions"] if x["id"] == sid), None)
        if sub: send_submission(chat_id, sub)
        else: safe("sendMessage", {"chat_id": chat_id, "text": "❌ Not found",
                                   "reply_markup": admin_keyboard()})
        return
    parts = data.split(":")
    if parts[0] == "pick" and len(parts) == 3:
        kind, elang = parts[1], parts[2]
        animated_send(chat_id, f"✏️ {'Button' if kind=='btn' else 'Text'} "
                      f"({'English' if elang=='en' else 'Tiếng Việt'}) — choose:",
                      reply_markup=edit_list_keyboard(kind, elang))
    elif parts[0] in ("btn", "txt") and len(parts) == 3:
        kind, elang, key = parts
        cur = cfg["buttons"][elang][key] if kind == "btn" else cfg["texts"][elang][key]
        STATE[chat_id] = {"flow": "edit", "kind": kind, "lang": elang, "key": key}
        safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
            "text": f"Current:\n<code>{esc(cur)}</code>\n\nSend new "
                    f"{'button name' if kind=='btn' else 'text'}: (/cancel to stop)",
            "reply_markup": admin_keyboard()})

COMMANDS = {"/tasks": "tasks", "/balance": "balance", "/withdraw": "withdraw",
            "/profile": "profile", "/referrals": "referrals", "/top": "top",
            "/help": "help", "/more": "more"}

def handle_message(cfg, msg):
    user = msg.get("from") or {}; chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    ref_by = None
    if text.startswith("/start"):
        parts = text.split()
        if len(parts) > 1 and parts[1].startswith("ref_"):
            ref_by = parts[1][4:]
    if text in ADMIN_OLD: text = ADMIN[ADMIN_OLD[text]]
    record_user(cfg, user, chat_id, ref_by=ref_by)
    lang = lang_of(cfg, user); texts = cfg["texts"][lang]; buttons = cfg["buttons"][lang]
    owner = is_owner(user); state = STATE.get(chat_id) or {}

    if text == "/cancel":
        STATE.pop(chat_id, None)
        safe("sendMessage", {"chat_id": chat_id, "text": "❌ Cancelled",
             "reply_markup": admin_keyboard() if owner else menu_keyboard(cfg, user)})
        return

    # channel gate (owner bypass; unverifiable check allows through)
    if not owner and not is_member(user):
        send_gate(chat_id); return

    if owner and msg.get("document") and state.get("flow") not in ("edit", "add_task_desc"):
        # owner document = report file, unless in a flow expecting text
        if state.get("flow") not in ("task_submit", "submit"):
            cfg["report_file_id"] = msg["document"]["file_id"]; save_cfg(cfg)
            STATE.pop(chat_id, None)
            safe("sendMessage", {"chat_id": chat_id, "text": "✅ Report file saved!",
                 "reply_markup": admin_keyboard()})
            return

    all_labels = set(ADMIN.values())
    for l in ("en", "vi"): all_labels.update(cfg["buttons"][l].values())

    # active flows
    if state.get("flow") in ("submit", "task_submit") and text not in all_labels \
            and not text.startswith("/"):
        task = None
        if state.get("flow") == "task_submit":
            task = next((t for t in cfg["tasks"] if t["id"] == state.get("task_id")), None)
        STATE.pop(chat_id, None)
        handle_submit(cfg, user, chat_id, msg, task=task); return
    if state.get("flow") == "wd_amount" and text and not text.startswith("/"):
        try:
            amt = round(float(text.replace("$", "").strip()), 2)
        except Exception:
            amt = 0
        bal = balance_of(cfg, user.get("id"))
        if amt < MIN_WITHDRAW or amt > bal:
            safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
                 "text": f"⚠️ Amount must be between ${money(MIN_WITHDRAW)} and ${money(bal)}. "
                         "Send amount again or /cancel.",
                 "reply_markup": menu_keyboard(cfg, user)}); return
        STATE[chat_id] = {"flow": "wd_address", "method": state["method"], "amount": amt}
        addr_label = "USDT (BEP20) wallet address" if "USDT" in state["method"] else "bKash number"
        animated_send(chat_id, f"📥 Send your {addr_label}:",
                      reply_markup=menu_keyboard(cfg, user), mid="🚀 ..."); return
    if state.get("flow") == "wd_address" and text and not text.startswith("/"):
        amt = float(state["amount"]); method = state["method"]
        if amt > balance_of(cfg, user.get("id")):
            STATE.pop(chat_id, None)
            animated_send(chat_id, "⚠️ Insufficient balance.",
                          reply_markup=menu_keyboard(cfg, user), mid="🚀 ..."); return
        add_balance(cfg, user.get("id"), -amt)  # hold
        w = {"id": (cfg["withdrawals"][-1]["id"] + 1 if cfg["withdrawals"] else 1),
             "uid": str(user.get("id")), "name": user.get("first_name", ""),
             "username": user.get("username", ""), "amount": amt, "method": method,
             "address": text, "status": "pending", "time": now_str(), "ts": time.time()}
        cfg["withdrawals"].append(w); save_cfg(cfg); STATE.pop(chat_id, None)
        oc = owner_chat(cfg)
        if oc:
            un = user.get("username")
            safe("sendMessage", {"chat_id": oc, "parse_mode": "HTML",
                "text": f"🚀 <b>Withdraw request #{w['id']}</b>\n{esc(w['name'])} "
                        f"{('@'+esc(un)) if un else ''}\nUID: <code>{w['uid']}</code>\n"
                        f"💰 ${money(amt)} via {esc(method)}\n📥 <code>{esc(text)}</code>",
                "reply_markup": {"inline_keyboard": [[
                    {"text": "✅✨ APPROVE", "callback_data": f"wdreq:approve:{w['id']}", "style": "success"},
                    {"text": "❌ REJECT", "callback_data": f"wdreq:reject:{w['id']}", "style": "danger"}]]}})
        animated_send(chat_id,
            f"✅ Withdraw request #{w['id']} sent!\n💰 ${money(amt)} via {esc(method)}\n"
            "⏳ Waiting for owner approval.",
            reply_markup=menu_keyboard(cfg, user), mid="🚀 Sending..."); return
    if owner and state.get("flow") == "add_task_title" and text:
        STATE[chat_id] = {"flow": "add_task_reward", "title": text}
        animated_send(chat_id, "💰 Send reward in $ (example: 0.10):",
                      reply_markup=admin_keyboard(), mid="➕ ..."); return
    if owner and state.get("flow") == "add_task_reward" and text:
        try: reward = round(float(text.replace("$", "").strip()), 4)
        except Exception: reward = 0
        if reward <= 0:
            safe("sendMessage", {"chat_id": chat_id, "text": "⚠️ Send reward like: 0.10",
                 "reply_markup": admin_keyboard()}); return
        STATE[chat_id] = {"flow": "add_task_desc", "title": state["title"], "reward": reward}
        animated_send(chat_id, "📝 Send task description / instructions:",
                      reply_markup=admin_keyboard(), mid="➕ ..."); return
    if owner and state.get("flow") == "add_task_desc" and text:
        task = {"id": (cfg["tasks"][-1]["id"] + 1 if cfg["tasks"] else 1),
                "title": state["title"], "reward": state["reward"],
                "desc": text, "active": True, "time": now_str()}
        cfg["tasks"].append(task); save_cfg(cfg); STATE.pop(chat_id, None)
        animated_send(chat_id,
            f"✅ Task #{task['id']} added!\n🎯 {esc(task['title'])} · ${money(task['reward'])}",
            reply_markup=admin_keyboard(), mid="💾 Saving..."); return
    if owner and state.get("flow") == "edit" and text:
        kind, elang, key = state["kind"], state["lang"], state["key"]
        if kind == "btn": cfg["buttons"][elang][key] = text
        else: cfg["texts"][elang][key] = text
        save_cfg(cfg); STATE.pop(chat_id, None)
        animated_send(chat_id, "✅ Saved!", reply_markup=admin_keyboard(), mid="💾 Saving...")
        return
    if owner and state.get("flow") == "upload":
        safe("sendMessage", {"chat_id": chat_id,
             "text": "📁 Send the report file (document) now. /cancel to stop",
             "reply_markup": admin_keyboard()}); return
    if owner and state.get("flow") == "set_balance" and text:
        parts = text.replace(",", " ").split()
        try:
            uid, amt = parts[0], parts[1]
            if amt.startswith(("+", "-")) and len(amt) > 1:
                new = balance_of(cfg, uid) + float(amt)
            else:
                new = float(amt)
            cfg["balances"][uid] = round(new, 4)
            save_cfg(cfg); STATE.pop(chat_id, None)
            animated_send(chat_id, f"✅ Balance UID <code>{esc(uid)}</code>: "
                          f"<b>${money(new)}</b>",
                          reply_markup=admin_keyboard(), mid="💾 Saving...")
        except Exception:
            safe("sendMessage", {"chat_id": chat_id,
                 "text": "⚠️ Send like: 123456 500  (set)  or  123456 +500  (add)",
                 "reply_markup": admin_keyboard()})
        return

    if text.startswith("/start") or text == "/menu":
        STATE.pop(chat_id, None)
        animated_send(chat_id, esc(texts["welcome"]),
                      reply_markup=menu_keyboard(cfg, user), mid="👋 ...")
        return
    if text in ("/admin", "/panel"):
        if owner:
            animated_send(chat_id, "👑✨ <b>ADMIN PANEL</b>\n" + DIV, reply_markup=admin_keyboard(),
                          mid="👑 Opening...")
        return

    # admin buttons
    if owner and text == ADMIN["panel"]:
        animated_send(chat_id, "👑✨ <b>ADMIN PANEL</b>\n" + DIV, reply_markup=admin_keyboard(),
                      mid="👑 Opening..."); return
    if owner and text == ADMIN["back"]:
        animated_send(chat_id, esc(texts["welcome"]), reply_markup=menu_keyboard(cfg, user),
                      mid="🔙 ..."); return
    if owner and text == ADMIN["add_task"]:
        STATE[chat_id] = {"flow": "add_task_title"}
        animated_send(chat_id, "➕ Send task title:", reply_markup=admin_keyboard(),
                      mid="➕ ..."); return
    if owner and text == ADMIN["tasks_list"]:
        if not cfg["tasks"]:
            animated_send(chat_id, "📋 No tasks yet. Tap ➕ ADD TASK.",
                          reply_markup=admin_keyboard(), mid="📋 Checking..."); return
        lines = [f"📋 <b>Tasks: {len([t for t in cfg['tasks'] if t.get('active', True)])} active</b>"]
        rows = []
        for t in cfg["tasks"]:
            lines.append(f"#{t['id']} {esc(t['title'])} · ${money(t['reward'])} · "
                         f"{'✅ active' if t.get('active', True) else '🗑 removed'}")
            if t.get("active", True):
                rows.append([{"text": f"🗑 Remove #{t['id']} {t['title']}",
                              "callback_data": f"deltask:{t['id']}", "style": "danger"}])
        animated_send(chat_id, "\n".join(lines),
                      reply_markup={"inline_keyboard": rows} if rows else admin_keyboard(),
                      mid="📋 Checking..."); return
    if owner and text == ADMIN["withdrawals"]:
        pend = [w for w in cfg["withdrawals"] if w.get("status") == "pending"]
        if not pend:
            animated_send(chat_id, "🚀 No pending withdrawals.", reply_markup=admin_keyboard(),
                          mid="🚀 Checking..."); return
        lines = [f"🚀 <b>Pending withdrawals: {len(pend)}</b>"]
        rows = []
        for w in pend[-10:]:
            lines.append(f"#{w['id']} {esc(w['name'])} · ${money(w['amount'])} · "
                         f"{esc(w['method'])} · <code>{esc(w['address'])}</code>")
            rows.append([
                {"text": f"✅ Approve #{w['id']}", "callback_data": f"wdreq:approve:{w['id']}", "style": "success"},
                {"text": f"❌ Reject #{w['id']}", "callback_data": f"wdreq:reject:{w['id']}", "style": "danger"}])
        animated_send(chat_id, "\n".join(lines), reply_markup={"inline_keyboard": rows},
                      mid="🚀 Checking..."); return
    if owner and text == ADMIN["submissions"]:
        subs = list(reversed(cfg["submissions"][-10:]))
        if not subs:
            animated_send(chat_id, "📥 No submissions yet.", reply_markup=admin_keyboard(),
                          mid="📥 Checking..."); return
        lines = [f"📥 <b>Submissions: {len(cfg['submissions'])}</b> (tap to view)"]
        rows = []
        for sub in subs:
            un = sub.get("username")
            lines.append(f"#{sub['id']} {esc(sub.get('name',''))} {('@'+esc(un)) if un else ''} "
                         f"· {sub['type']} · {esc(sub.get('status',''))} · {sub.get('time','')}")
            rows.append([{"text": f"📥 #{sub['id']} {sub.get('name','')} ({sub['type']})",
                          "callback_data": f"view:{sub['id']}", "style": "primary"}])
        animated_send(chat_id, "\n".join(lines), reply_markup={"inline_keyboard": rows},
                      mid="📥 Checking..."); return
    if owner and text == ADMIN["edit_buttons"]:
        animated_send(chat_id, "✏️ Edit buttons — which language?",
                      reply_markup=lang_pick_keyboard("btn")); return
    if owner and text == ADMIN["edit_texts"]:
        animated_send(chat_id, "📝 Edit texts — which language?",
                      reply_markup=lang_pick_keyboard("txt")); return
    if owner and text == ADMIN["users"]:
        lines = [f"👥 <b>Total users: {len(cfg['users'])}</b>"]
        for uid, u in cfg["users"].items():
            un = u.get("username")
            lines.append(f"• {esc(u.get('name',''))} {('@'+esc(un)) if un else ''} "
                         f"· UID <code>{uid}</code> · ${money(balance_of(cfg, uid))} "
                         f"· {u.get('lang','en').upper()}")
        animated_send(chat_id, "\n".join(lines), reply_markup=admin_keyboard(),
                      mid="👥 Counting..."); return
    if owner and text == ADMIN["upload"]:
        STATE[chat_id] = {"flow": "upload"}
        animated_send(chat_id, "📁 Send the report file (document) now.",
                      reply_markup=admin_keyboard(), mid="📁 ..."); return
    if owner and text == ADMIN["set_balance"]:
        STATE[chat_id] = {"flow": "set_balance"}
        animated_send(chat_id, "💵 Send UID and amount:\n<code>123456 0.50</code> = set\n"
                      "<code>123456 +0.50</code> = add",
                      reply_markup=admin_keyboard(), mid="💵 ..."); return

    # commands + buttons
    key = COMMANDS.get(text.split()[0]) if text.startswith("/") else None
    if key is None:
        for k, label in buttons.items():
            if text == label: key = k; break
    if key is None:
        for l in ("en", "vi"):
            for k, label in cfg["buttons"][l].items():
                if text == label: key = k; break
    if key == "tasks": show_tasks(cfg, user, chat_id); return
    if key == "top": show_top(cfg, user, chat_id); return
    if key == "balance": show_balance(cfg, user, chat_id); return
    if key == "withdraw": show_withdraw(cfg, user, chat_id); return
    if key == "referrals": show_referrals(cfg, user, chat_id); return
    if key == "profile": show_profile(cfg, user, chat_id); return
    if key == "help":
        animated_send(chat_id, esc(texts["help"]), reply_markup=menu_keyboard(cfg, user),
                      mid="💬 ..."); return
    if key == "more":
        animated_send(chat_id, "🫧➕✨ <b>MORE OPTIONS</b>\n" + DIV, reply_markup=more_keyboard(cfg, user),
                      mid="➕ Opening..."); return
    if key == "back":
        animated_send(chat_id, esc(texts["welcome"]), reply_markup=menu_keyboard(cfg, user),
                      mid="🔙 ..."); return
    if key == "language":
        animated_send(chat_id, esc(texts["choose_lang"]),
                      reply_markup=lang_choice_keyboard(), mid="🌐 ..."); return
    if key == "submit":
        STATE[chat_id] = {"flow": "submit"}
        animated_send(chat_id, esc(texts["submit"]),
                      reply_markup=more_keyboard(cfg, user), mid="📤 ..."); return
    if key == "report":
        if cfg.get("report_file_id"):
            safe("sendChatAction", {"chat_id": chat_id, "action": "upload_document"})
            safe("sendMessage", {"chat_id": chat_id, "text": esc(texts["report"]),
                 "reply_markup": more_keyboard(cfg, user)})
            safe("sendDocument", {"chat_id": chat_id, "document": cfg["report_file_id"]})
        else:
            animated_send(chat_id, esc(texts["no_report"]),
                          reply_markup=more_keyboard(cfg, user), mid="📁 Checking...")
        return
    if key in ("owner", "price", "time", "requirement", "channel"):
        animated_send(chat_id, esc(texts[key]), reply_markup=more_keyboard(cfg, user),
                      mid="🔍 Opening..."); return
    if not owner and submission_of(msg)[1]:
        handle_submit(cfg, user, chat_id, msg); return
    if text:
        animated_send(chat_id, esc(texts["welcome"]), reply_markup=menu_keyboard(cfg, user),
                      mid="👋 ...")

def handle_update(upd):
    cfg = load_cfg()
    if upd.get("callback_query"): handle_callback(cfg, upd["callback_query"])
    elif upd.get("message"): handle_message(cfg, upd["message"])

class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
    def log_message(self, *a): pass

def main():
    threading.Thread(target=lambda: HTTPServer(("0.0.0.0", PORT), Health).serve_forever(),
                     daemon=True).start()
    print("Work Submit Bot running (polling)...", flush=True)
    offset = 0
    while True:
        try:
            r = tg("getUpdates", {"offset": offset, "timeout": 30})
            for upd in r.get("result", []):
                offset = upd["update_id"] + 1
                try: handle_update(upd)
                except Exception as e: print("update error:", e)
        except Exception as e:
            print("poll error:", e); time.sleep(3)

if __name__ == "__main__":
    main()
