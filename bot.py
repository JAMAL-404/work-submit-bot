#!/usr/bin/env python3
"""Work Submit Bot by Rafsan. Stdlib only. Token from BOT_TOKEN env.
Health server on PORT. Railway-ready: python3 bot.py
Config/users/balances/report file_id in config.json
(note: may reset on redeploy/restart without a Railway volume).
"""
import os, json, time, threading, urllib.request, html
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("BOT_TOKEN", "")
PORT = int(os.environ.get("PORT", "10000"))
OWNER_USERNAMES = {"vlam_ayp", "regular_facebook"}
OWNER_ID_ENV = os.environ.get("OWNER_ID", "").strip()
CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

KEYS = ["submit", "owner", "price", "time", "requirement", "report", "balance", "channel"]
DEFAULT_BUTTONS = {
    "en": {"submit": "📤 SUBMIT WORK", "owner": "💎 OWNER", "price": "💰 PRICE LIST",
           "time": "🕐 SUBMIT TIME", "requirement": "📋 REQUIREMENT",
           "report": "📁 REPORT FILE", "balance": "💵 BALANCE", "language": "🌐 LANGUAGE", "channel": "🚀 CHANNEL"},
    "vi": {"submit": "📤 GỬI CÔNG VIỆC", "owner": "💎 CHỦ SỞ HỮU", "price": "💰 BẢNG GIÁ",
           "time": "🕐 THỜI GIAN GỬI", "requirement": "📋 YÊU CẦU",
           "report": "📁 FILE BÁO CÁO", "balance": "💵 SỐ DƯ", "language": "🌐 NGÔN NGỮ", "channel": "🚀 KÊNH"},
}
DEFAULT_TEXTS = {
    "en": {
        "welcome": "👋 Welcome!\nChoose an option below.",
        "submit": "📤 Send your work now (text, file or photo).",
        "owner": "💎 Owner: @vlam_ayp",
        "channel": "🚀 Channel: https://t.me/BETASHOP_ayp",
        "price": "💰 PRICE LIST\nContact owner for prices.",
        "time": "🕐 SUBMIT TIME\nContact owner for submit time.",
        "requirement": "📋 REQUIREMENT\nContact owner for requirements.",
        "report": "📁 REPORT FILE",
        "balance": "💵 Your balance: {balance}",
        "submitted": "✅ Work submitted! Thank you.",
        "no_report": "📁 No report file yet.",
        "choose_lang": "🌐 Choose language / Chọn ngôn ngữ:",
        "lang_set": "✅ Language: English",
    },
    "vi": {
        "welcome": "👋 Chào mừng bạn!\nHãy chọn một mục bên dưới.",
        "submit": "📤 Hãy gửi công việc của bạn ngay (văn bản, file hoặc ảnh).",
        "owner": "💎 Chủ sở hữu: @vlam_ayp",
        "channel": "🚀 Kênh: https://t.me/BETASHOP_ayp",
        "price": "💰 BẢNG GIÁ\nLiên hệ chủ sở hữu để biết giá.",
        "time": "🕐 THỜI GIAN GỬI\nLiên hệ chủ sở hữu để biết thời gian gửi.",
        "requirement": "📋 YÊU CẦU\nLiên hệ chủ sở hữu để biết yêu cầu.",
        "report": "📁 FILE BÁO CÁO",
        "balance": "💵 Số dư của bạn: {balance}",
        "submitted": "✅ Đã gửi công việc! Cảm ơn bạn.",
        "no_report": "📁 Chưa có file báo cáo.",
        "choose_lang": "🌐 Choose language / Chọn ngôn ngữ:",
        "lang_set": "✅ Ngôn ngữ: Tiếng Việt",
    },
}
ADMIN = {"panel": "👑 ADMIN PANEL", "edit_buttons": "✏️ EDIT BUTTONS",
         "edit_texts": "📝 EDIT TEXTS", "users": "👥 TOTAL USERS",
         "upload": "📁 UPLOAD REPORT", "set_balance": "💵 SET BALANCE", "back": "🔙 BACK",
         "submissions": "📥 SUBMISSIONS"}
STATE = {}  # chat_id -> flow dict

def load_cfg():
    try:
        cfg = json.load(open(CFG_FILE))
    except Exception:
        cfg = {}
    cfg.setdefault("buttons", {}); cfg.setdefault("texts", {})
    for lang in ("en", "vi"):
        b = dict(DEFAULT_BUTTONS[lang]); b.update(cfg["buttons"].get(lang) or {})
        cfg["buttons"][lang] = b
        t = dict(DEFAULT_TEXTS[lang]); t.update(cfg["texts"].get(lang) or {})
        if "Regular_Facebook" in t.get("owner",""): t["owner"] = t["owner"].replace("@Regular_Facebook", "@vlam_ayp")
        if "EarningByRafsan" in t.get("channel",""): t["channel"] = t["channel"].replace("https://t.me/EarningByRafsan", "https://t.me/BETASHOP_ayp")
        cfg["texts"][lang] = t
    cfg.setdefault("users", {}); cfg.setdefault("balances", {})
    cfg.setdefault("report_file_id", None); cfg.setdefault("owner_chat_id", None)
    cfg.setdefault("submissions", [])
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

def animated_send(chat_id, text, reply_markup=None, mid="🔍 Opening..."):
    """Typing -> Loading -> mid -> final, editing same message (~0.7s)."""
    safe("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    loading = {"chat_id": chat_id, "text": "⏳ Loading..."}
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

def record_user(cfg, user, chat_id):
    uid = str(user.get("id")); old = cfg["users"].get(uid) or {}
    cfg["users"][uid] = {"name": user.get("first_name", "") or old.get("name", ""),
                         "username": user.get("username", "") or old.get("username", ""),
                         "lang": old.get("lang", "en")}
    if is_owner(user): cfg["owner_chat_id"] = chat_id
    save_cfg(cfg)

def menu_keyboard(cfg, user):
    b = cfg["buttons"][lang_of(cfg, user)]
    def btn(k, style): return {"text": b[k], "style": style}
    rows = [[btn("submit", "success")],
            [btn("owner", "primary"), btn("price", "danger")],
            [btn("time", "primary"), btn("requirement", "danger")],
            [btn("report", "primary"), btn("balance", "danger")],
            [btn("language", "primary"), btn("channel", "success")]]
    if is_owner(user):
        rows.append([{"text": ADMIN["panel"], "style": "primary"}])
    return {"keyboard": rows, "resize_keyboard": True, "is_persistent": True}

def admin_keyboard():
    return {"keyboard": [
        [{"text": ADMIN["edit_buttons"], "style": "success"},
         {"text": ADMIN["edit_texts"], "style": "danger"}],
        [{"text": ADMIN["users"], "style": "primary"},
         {"text": ADMIN["upload"], "style": "danger"}],
        [{"text": ADMIN["submissions"], "style": "success"}],
        [{"text": ADMIN["set_balance"], "style": "primary"},
         {"text": ADMIN["back"], "style": "success"}]],
        "resize_keyboard": True, "is_persistent": True}

def esc(s): return html.escape(str(s))

def owner_chat(cfg):
    return int(OWNER_ID_ENV) if OWNER_ID_ENV else cfg.get("owner_chat_id")

def submission_of(msg):
    for kind in ("document","photo","video","audio","voice","animation","sticker"):
        if msg.get(kind):
            v=msg[kind]
            fid=v[-1]["file_id"] if kind=="photo" else v.get("file_id")
            return kind, fid
    return "text", None

def handle_submit(cfg, user, chat_id, msg):
    lang = lang_of(cfg, user); oc = owner_chat(cfg)
    kind, fid = submission_of(msg)
    sub = {"id": (cfg["submissions"][-1]["id"]+1 if cfg["submissions"] else 1),
           "uid": str(user.get("id")), "name": user.get("first_name",""),
           "username": user.get("username",""), "type": kind, "file_id": fid,
           "text": msg.get("text") or msg.get("caption") or "",
           "time": time.strftime("%d %b %I:%M %p", time.gmtime(time.time()+6*3600))}
    cfg["submissions"].append(sub); cfg["submissions"]=cfg["submissions"][-200:]
    save_cfg(cfg)
    if oc:
        un = user.get("username")
        safe("sendMessage", {"chat_id": oc, "parse_mode": "HTML",
            "text": f"📥 <b>New submission #{sub['id']} ({kind})</b>\n{esc(user.get('first_name',''))} "
                    f"{('@'+esc(un)) if un else ''}\nUID: <code>{user.get('id')}</code> · {sub['time']}"})
        safe("forwardMessage", {"chat_id": oc, "from_chat_id": chat_id,
                                "message_id": msg["message_id"]})
    animated_send(chat_id, esc(cfg["texts"][lang]["submitted"]),
                  reply_markup=menu_keyboard(cfg, user), mid="📤 Sending...")

def send_submission(chat_id, sub):
    un=sub.get("username")
    head=(f"📥 <b>Submission #{sub['id']} ({sub['type']})</b>\n{esc(sub.get('name',''))} "
          f"{('@'+esc(un)) if un else ''}\nUID: <code>{sub['uid']}</code> · {sub.get('time','')}")
    safe("sendMessage", {"chat_id": chat_id, "parse_mode":"HTML", "text": head,
         "reply_markup": admin_keyboard()})
    fid=sub.get("file_id"); t=sub.get("type")
    if fid and t in ("document","photo","video","audio","voice","animation","sticker"):
        method={"document":"sendDocument","photo":"sendPhoto","video":"sendVideo",
                "audio":"sendAudio","voice":"sendVoice","animation":"sendAnimation",
                "sticker":"sendSticker"}[t]
        field={"document":"document","photo":"photo","video":"video","audio":"audio",
               "voice":"voice","animation":"animation","sticker":"sticker"}[t]
        payload={"chat_id":chat_id, field:fid}
        if sub.get("text") and t!="sticker": payload["caption"]=sub["text"][:1000]
        safe(method, payload)
    elif sub.get("text"):
        safe("sendMessage", {"chat_id": chat_id, "text": sub["text"]})

def lang_choice_keyboard():
    return {"inline_keyboard": [[
        {"text": "🇻🇳 TIẾNG VIỆT", "callback_data": "lang:vi", "style": "success"},
        {"text": "🇬🇧 ENGLISH", "callback_data": "lang:en", "style": "primary"}]]}

def edit_list_keyboard(kind, lang):
    items = KEYS + (["language"] if kind == "btn" else ["welcome"])
    rows, row = [], []
    for k in items:
        row.append({"text": k.upper(), "callback_data": f"{kind}:{lang}:{k}",
                    "style": "primary" if len(row) % 2 == 0 else "danger"})
        if len(row) == 2: rows.append(row); row = []
    if row: rows.append(row)
    return {"inline_keyboard": rows}

def lang_pick_keyboard(kind):
    return {"inline_keyboard": [[
        {"text": "🇬🇧 ENGLISH", "callback_data": f"pick:{kind}:en", "style": "primary"},
        {"text": "🇻🇳 TIẾNG VIỆT", "callback_data": f"pick:{kind}:vi", "style": "success"}]]}

def handle_callback(cfg, cb):
    user = cb.get("from") or {}; chat_id = cb["message"]["chat"]["id"]
    data = cb.get("data") or ""
    safe("answerCallbackQuery", {"callback_query_id": cb["id"]})
    record_user(cfg, user, chat_id)
    if data.startswith("lang:"):
        lang = data.split(":")[1]
        cfg["users"][str(user.get("id"))]["lang"] = lang; save_cfg(cfg)
        animated_send(chat_id, esc(cfg["texts"][lang]["lang_set"]) + "\n" +
                      esc(cfg["texts"][lang]["welcome"]),
                      reply_markup=menu_keyboard(cfg, user), mid="🌐 ...")
        return
    if not is_owner(user): return
    if data.startswith("view:"):
        sid=int(data.split(":")[1])
        sub=next((x for x in cfg["submissions"] if x["id"]==sid), None)
        if sub: send_submission(chat_id, sub)
        else: safe("sendMessage", {"chat_id":chat_id,"text":"❌ Not found","reply_markup":admin_keyboard()})
        return
    parts = data.split(":")
    if parts[0] == "pick" and len(parts) == 3:
        kind, lang = parts[1], parts[2]
        animated_send(chat_id, f"✏️ {'Button' if kind=='btn' else 'Text'} "
                      f"({'English' if lang=='en' else 'Tiếng Việt'}) — choose:",
                      reply_markup=edit_list_keyboard(kind, lang))
    elif parts[0] in ("btn", "txt") and len(parts) == 3:
        kind, lang, key = parts
        cur = cfg["buttons"][lang][key] if kind == "btn" else cfg["texts"][lang][key]
        STATE[chat_id] = {"flow": "edit", "kind": kind, "lang": lang, "key": key}
        safe("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
            "text": f"Current:\n<code>{esc(cur)}</code>\n\nSend new "
                    f"{'button name' if kind=='btn' else 'text'}: (/cancel to stop)",
            "reply_markup": admin_keyboard()})

def handle_message(cfg, msg):
    user = msg.get("from") or {}; chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    record_user(cfg, user, chat_id)
    lang = lang_of(cfg, user); texts = cfg["texts"][lang]; buttons = cfg["buttons"][lang]
    owner = is_owner(user); state = STATE.get(chat_id) or {}

    if text == "/cancel":
        STATE.pop(chat_id, None)
        safe("sendMessage", {"chat_id": chat_id, "text": "❌ Cancelled",
             "reply_markup": admin_keyboard() if owner else menu_keyboard(cfg, user)})
        return

    # Owner document = new report file (any time, unless editing)
    if owner and msg.get("document") and state.get("flow") != "edit":
        cfg["report_file_id"] = msg["document"]["file_id"]; save_cfg(cfg)
        STATE.pop(chat_id, None)
        safe("sendMessage", {"chat_id": chat_id, "text": "✅ Report file saved!",
             "reply_markup": admin_keyboard()})
        return

    # Active flows first (but a button tap cancels submit-wait)
    all_labels = set()
    for l in ("en", "vi"): all_labels.update(cfg["buttons"][l].values())
    all_labels.update(ADMIN.values())
    if state.get("flow") == "submit" and text not in all_labels:
        STATE.pop(chat_id, None); handle_submit(cfg, user, chat_id, msg); return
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
                new = float(cfg["balances"].get(uid, 0)) + float(amt)
            else:
                new = float(amt)
            cfg["balances"][uid] = int(new) if new == int(new) else new
            save_cfg(cfg); STATE.pop(chat_id, None)
            animated_send(chat_id, f"✅ Balance UID <code>{esc(uid)}</code>: "
                          f"<b>{cfg['balances'][uid]}</b>",
                          reply_markup=admin_keyboard(), mid="💾 Saving...")
        except Exception:
            safe("sendMessage", {"chat_id": chat_id,
                 "text": "⚠️ Send like: 123456 500  (set)  or  123456 +500  (add)",
                 "reply_markup": admin_keyboard()})
        return

    if text in ("/start", "/menu"):
        STATE.pop(chat_id, None)
        animated_send(chat_id, esc(texts["welcome"]),
                      reply_markup=menu_keyboard(cfg, user), mid="👋 ...")
        return

    # Admin panel (owner only)
    if text in ("/admin", "/panel"):
        if owner:
            animated_send(chat_id, "👑 <b>ADMIN PANEL</b>", reply_markup=admin_keyboard(),
                          mid="👑 Opening...")
        return
    if owner and text == ADMIN["submissions"]:
        subs=list(reversed(cfg["submissions"][-10:]))
        if not subs:
            animated_send(chat_id, "📥 No submissions yet.", reply_markup=admin_keyboard(),
                          mid="📥 Checking..."); return
        lines=[f"📥 <b>Submissions: {len(cfg['submissions'])}</b> (tap to view)"]
        rows=[]
        for sub in subs:
            un=sub.get("username")
            lines.append(f"#{sub['id']} {esc(sub.get('name',''))} {('@'+esc(un)) if un else ''} "
                         f"· {sub['type']} · {sub.get('time','')}")
            rows.append([{"text": f"📥 #{sub['id']} {sub.get('name','')} ({sub['type']})",
                          "callback_data": f"view:{sub['id']}", "style":"primary"}])
        animated_send(chat_id, "\n".join(lines), reply_markup={"inline_keyboard":rows},
                      mid="📥 Checking..."); return
    if owner and text == ADMIN["panel"]:
        animated_send(chat_id, "👑 <b>ADMIN PANEL</b>", reply_markup=admin_keyboard(),
                      mid="👑 Opening..."); return
    if owner and text == ADMIN["back"]:
        animated_send(chat_id, esc(texts["welcome"]), reply_markup=menu_keyboard(cfg, user),
                      mid="🔙 ..."); return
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
                         f"· UID <code>{uid}</code> · {u.get('lang','en').upper()}")
        animated_send(chat_id, "\n".join(lines), reply_markup=admin_keyboard(),
                      mid="👥 Counting..."); return
    if owner and text == ADMIN["upload"]:
        STATE[chat_id] = {"flow": "upload"}
        animated_send(chat_id, "📁 Send the report file (document) now.",
                      reply_markup=admin_keyboard(), mid="📁 ..."); return
    if owner and text == ADMIN["set_balance"]:
        STATE[chat_id] = {"flow": "set_balance"}
        animated_send(chat_id, "💵 Send UID and amount:\n<code>123456 500</code> = set\n"
                      "<code>123456 +500</code> = add",
                      reply_markup=admin_keyboard(), mid="💵 ..."); return

    # Main buttons (match current language, fall back to either language)
    key = None
    for k, label in buttons.items():
        if text == label: key = k; break
    if key is None:
        for l in ("en", "vi"):
            for k, label in cfg["buttons"][l].items():
                if text == label: key = k; break
    if key == "language":
        animated_send(chat_id, esc(texts["choose_lang"]),
                      reply_markup=lang_choice_keyboard(), mid="🌐 ..."); return
    if key == "submit":
        STATE[chat_id] = {"flow": "submit"}
        animated_send(chat_id, esc(texts["submit"]),
                      reply_markup=menu_keyboard(cfg, user), mid="📤 ..."); return
    if key == "report":
        if cfg.get("report_file_id"):
            safe("sendChatAction", {"chat_id": chat_id, "action": "upload_document"})
            safe("sendMessage", {"chat_id": chat_id, "text": esc(texts["report"]),
                 "reply_markup": menu_keyboard(cfg, user)})
            safe("sendDocument", {"chat_id": chat_id, "document": cfg["report_file_id"]})
        else:
            animated_send(chat_id, esc(texts["no_report"]),
                          reply_markup=menu_keyboard(cfg, user), mid="📁 Checking...")
        return
    if key == "balance":
        bal = cfg["balances"].get(str(user.get("id")), 0)
        t = texts["balance"]
        t = t.replace("{balance}", str(bal)) if "{balance}" in t else f"{t}\n💵 {bal}"
        animated_send(chat_id, esc(t), reply_markup=menu_keyboard(cfg, user),
                      mid="💵 Checking..."); return
    if key in ("owner", "price", "time", "requirement", "channel"):
        animated_send(chat_id, esc(texts[key]), reply_markup=menu_keyboard(cfg, user),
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
