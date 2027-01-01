#!/usr/bin/env python3
"""Simple Work Submit Bot by Rafsan. Stdlib only. Token from BOT_TOKEN env.
Health server on PORT. Railway-ready: python3 bot.py
Menu ONLY: FILE SUBMIT / SUPPORT · CHANNEL / OWNER · TODAY TASK
Owner also ADMIN PANEL. Config in config.json (may reset on redeploy
without a Railway volume).
"""
import os, json, time, threading, urllib.request, html
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("BOT_TOKEN", "")
PORT = int(os.environ.get("PORT", "10000"))
OWNER_USERNAMES = {"vlam_ayp", "regular_facebook"}
OWNER_ID_ENV = os.environ.get("OWNER_ID", "").strip()
CHANNEL_URL = "https://t.me/BETASHOP_ayp"
CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

KEYS = ["submit", "support", "channel", "owner", "task"]
DEFAULT_BUTTONS = {"submit": "📁 FILE SUBMIT", "support": "🆘 SUPPORT",
                   "channel": "📣 CHANNEL", "owner": "💎 OWNER",
                   "task": "🎯 TODAY TASK"}
DEFAULT_TEXTS = {
    "welcome": "👋 Welcome!\nChoose an option below 👇",
    "submit": "📁 FILE SUBMIT\nSend your file, photo or text now.",
    "support": "🆘 SUPPORT\nContact owner: @vlam_ayp",
    "channel": "📣 CHANNEL\nhttps://t.me/BETASHOP_ayp",
    "owner": "💎 OWNER\n@vlam_ayp",
    "submitted": "✅ Submitted! Owner will check it.",
    "no_task": "🎯 No task today.",
}
ADMIN = {"panel": "👑 ADMIN PANEL", "submissions": "📥 SUBMISSIONS",
         "add_task": "➕ ADD TASK", "tasks_list": "📋 TASKS LIST",
         "users": "👥 TOTAL USERS", "edit_buttons": "✏️ EDIT BUTTONS",
         "edit_texts": "📝 EDIT TEXTS", "back": "🔙 BACK"}
STATE = {}

def load_cfg():
    try: cfg = json.load(open(CFG_FILE))
    except Exception: cfg = {}
    # migrate old per-language config: keep only en buttons/texts if present
    b = cfg.get("buttons") or {}
    if "en" in b: b = b["en"]
    cfg["buttons"] = {**DEFAULT_BUTTONS,
                      **{k: v for k, v in b.items() if k in KEYS and isinstance(v, str)}}
    # untouched old labels -> simple new labels
    old = {"📤 SUBMIT WORK", "📤✨ SUBMIT WORK", "💎 OWNER", "💠 OWNER",
           "🚀 CHANNEL", "📣🚀 CHANNEL", "🎯 TASKS", "✨🎯 TASKS"}
    for k in KEYS:
        if cfg["buttons"][k] in old:
            cfg["buttons"][k] = DEFAULT_BUTTONS[k]
    t = cfg.get("texts") or {}
    if "en" in t: t = t["en"]
    cfg["texts"] = {**DEFAULT_TEXTS,
                    **{k: v for k, v in t.items() if k in DEFAULT_TEXTS and isinstance(v, str)}}
    # old decorated texts -> simple
    for k in list(cfg["texts"]):
        if "🫧" in cfg["texts"][k] or "𝗪" in cfg["texts"][k] or "✨" in cfg["texts"][k]:
            cfg["texts"][k] = DEFAULT_TEXTS[k]
    if "Regular_Facebook" in cfg["texts"].get("owner", ""):
        cfg["texts"]["owner"] = cfg["texts"]["owner"].replace("@Regular_Facebook", "@vlam_ayp")
    for k, v in [("users", {}), ("tasks", []), ("submissions", []),
                 ("owner_chat_id", None)]:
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

def send(chat_id, text, reply_markup=None):
    safe("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    p = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup: p["reply_markup"] = reply_markup
    return safe("sendMessage", p)

def esc(s): return html.escape(str(s))

def is_owner(user):
    if not user: return False
    if (user.get("username") or "").lower() in OWNER_USERNAMES: return True
    return bool(OWNER_ID_ENV and str(user.get("id")) == OWNER_ID_ENV)

def now_str():
    return time.strftime("%d %b %Y %I:%M %p", time.gmtime(time.time() + 6 * 3600))

def record_user(cfg, user, chat_id):
    uid = str(user.get("id")); old = cfg["users"].get(uid) or {}
    cfg["users"][uid] = {"name": user.get("first_name", "") or old.get("name", ""),
                         "username": user.get("username", "") or old.get("username", "")}
    if is_owner(user): cfg["owner_chat_id"] = chat_id
    save_cfg(cfg)

def menu_keyboard(cfg, user):
    b = cfg["buttons"]
    rows = [[{"text": b["submit"], "style": "success"}],
            [{"text": b["support"], "style": "primary"},
             {"text": b["channel"], "style": "danger"}],
            [{"text": b["owner"], "style": "primary"},
             {"text": b["task"], "style": "success"}]]
    if is_owner(user):
        rows.append([{"text": ADMIN["panel"], "style": "primary"}])
    return {"keyboard": rows, "resize_keyboard": True, "is_persistent": True}

def admin_keyboard():
    return {"keyboard": [
        [{"text": ADMIN["submissions"], "style": "success"},
         {"text": ADMIN["add_task"], "style": "primary"}],
        [{"text": ADMIN["tasks_list"], "style": "primary"},
         {"text": ADMIN["users"], "style": "danger"}],
        [{"text": ADMIN["edit_buttons"], "style": "success"},
         {"text": ADMIN["edit_texts"], "style": "danger"}],
        [{"text": ADMIN["back"], "style": "success"}]],
        "resize_keyboard": True, "is_persistent": True}

def owner_chat(cfg):
    return int(OWNER_ID_ENV) if OWNER_ID_ENV else cfg.get("owner_chat_id")

def submission_of(msg):
    for kind in ("document", "photo", "video", "audio", "voice", "animation", "sticker"):
        if msg.get(kind):
            v = msg[kind]
            return kind, (v[-1]["file_id"] if kind == "photo" else v.get("file_id"))
    return "text", None

def handle_submit(cfg, user, chat_id, msg, task=None):
    kind, fid = submission_of(msg)
    sub = {"id": (cfg["submissions"][-1]["id"] + 1 if cfg["submissions"] else 1),
           "uid": str(user.get("id")), "name": user.get("first_name", ""),
           "username": user.get("username", ""), "type": kind, "file_id": fid,
           "text": msg.get("text") or msg.get("caption") or "",
           "time": now_str(), "ts": time.time(),
           "task_id": task["id"] if task else None,
           "task_title": task["title"] if task else None,
           "status": "pending" if task else "received"}
    cfg["submissions"].append(sub); cfg["submissions"] = cfg["submissions"][-500:]
    save_cfg(cfg)
    oc = owner_chat(cfg)
    if oc:
        un = user.get("username")
        head = (f"📥 New {'task ' if task else ''}submission #{sub['id']} ({kind})\n"
                f"{esc(user.get('first_name',''))} {('@'+esc(un)) if un else ''}\n"
                f"UID: <code>{user.get('id')}</code> · {sub['time']}")
        if task: head += f"\n🎯 Task: {esc(task['title'])}"
        payload = {"chat_id": oc, "parse_mode": "HTML", "text": head}
        if task:
            payload["reply_markup"] = {"inline_keyboard": [[
                {"text": "✅ APPROVE", "callback_data": f"tsub:approve:{sub['id']}", "style": "success"},
                {"text": "❌ REJECT", "callback_data": f"tsub:reject:{sub['id']}", "style": "danger"}]]}
        safe("sendMessage", payload)
        safe("forwardMessage", {"chat_id": oc, "from_chat_id": chat_id,
                                "message_id": msg["message_id"]})
    send(chat_id, esc(cfg["texts"]["submitted"]), menu_keyboard(cfg, user))

def send_submission(chat_id, sub):
    un = sub.get("username")
    head = (f"📥 Submission #{sub['id']} ({sub['type']})\n{esc(sub.get('name',''))} "
            f"{('@'+esc(un)) if un else ''}\nUID: <code>{sub['uid']}</code> · {sub.get('time','')}"
            f"\nStatus: {esc(sub.get('status',''))}"
            + (f"\n🎯 {esc(sub.get('task_title'))}" if sub.get("task_id") else ""))
    payload = {"chat_id": chat_id, "parse_mode": "HTML", "text": head,
               "reply_markup": admin_keyboard()}
    if sub.get("status") == "pending" and sub.get("task_id"):
        payload["reply_markup"] = {"inline_keyboard": [[
            {"text": "✅ APPROVE", "callback_data": f"tsub:approve:{sub['id']}", "style": "success"},
            {"text": "❌ REJECT", "callback_data": f"tsub:reject:{sub['id']}", "style": "danger"}]]}
    safe("sendMessage", payload)
    fid, t = sub.get("file_id"), sub.get("type")
    if fid and t in ("document", "photo", "video", "audio", "voice", "animation", "sticker"):
        method = {"document": "sendDocument", "photo": "sendPhoto", "video": "sendVideo",
                  "audio": "sendAudio", "voice": "sendVoice", "animation": "sendAnimation",
                  "sticker": "sendSticker"}[t]
        p = {"chat_id": chat_id, t: fid}
        if sub.get("text") and t != "sticker": p["caption"] = sub["text"][:1000]
        safe(method, p)
    elif sub.get("text"):
        safe("sendMessage", {"chat_id": chat_id, "text": sub["text"]})

def show_tasks(cfg, user, chat_id):
    active = [t for t in cfg["tasks"] if t.get("active", True)]
    if not active:
        send(chat_id, esc(cfg["texts"]["no_task"]), menu_keyboard(cfg, user)); return
    rows = [[{"text": f"🎯 {t['title']}", "callback_data": f"task:{t['id']}",
              "style": "success"}] for t in active]
    send(chat_id, "🎯 TODAY TASK\nSelect a task:", {"inline_keyboard": rows})

def edit_list_keyboard(kind):
    items = KEYS if kind == "btn" else list(DEFAULT_TEXTS.keys())
    rows, row = [], []
    for k in items:
        row.append({"text": k.upper(), "callback_data": f"{kind}:{k}", "style": "primary"})
        if len(row) == 2: rows.append(row); row = []
    if row: rows.append(row)
    return {"inline_keyboard": rows}

def notify(uid, text):
    try: safe("sendMessage", {"chat_id": int(uid), "parse_mode": "HTML", "text": text})
    except Exception: pass

def decide_task_sub(cfg, chat_id, sid, approve):
    sub = next((x for x in cfg["submissions"] if x["id"] == sid), None)
    if not sub or sub.get("status") != "pending":
        send(chat_id, "⚠️ Already decided / not found.", admin_keyboard()); return
    sub["status"] = "approved" if approve else "rejected"; save_cfg(cfg)
    notify(sub["uid"], f"{'✅' if approve else '❌'} Your task submission #{sid} was "
                       f"<b>{sub['status']}</b>.")
    send(chat_id, f"{'✅ Approved' if approve else '❌ Rejected'} #{sid} · "
                  f"UID <code>{sub['uid']}</code>", admin_keyboard())

def handle_callback(cfg, cb):
    user = cb.get("from") or {}; chat_id = cb["message"]["chat"]["id"]
    data = cb.get("data") or ""
    record_user(cfg, user, chat_id)
    safe("answerCallbackQuery", {"callback_query_id": cb["id"]})
    if data.startswith("task:"):
        tid = int(data.split(":")[1])
        task = next((t for t in cfg["tasks"] if t["id"] == tid and t.get("active", True)), None)
        if not task:
            send(chat_id, "🎯 Task not available.", menu_keyboard(cfg, user)); return
        rows = [[{"text": "▶️ Start task", "callback_data": f"taskstart:{tid}", "style": "success"}]]
        send(chat_id, f"🎯 <b>{esc(task['title'])}</b>\n\n{esc(task.get('desc',''))}",
             {"inline_keyboard": rows}); return
    if data.startswith("taskstart:"):
        tid = int(data.split(":")[1])
        task = next((t for t in cfg["tasks"] if t["id"] == tid and t.get("active", True)), None)
        if not task:
            send(chat_id, "🎯 Task not available.", menu_keyboard(cfg, user)); return
        STATE[chat_id] = {"flow": "task_submit", "task_id": tid}
        send(chat_id, f"▶️ <b>{esc(task['title'])}</b>\nSend your work now (file, photo or text). /cancel to stop.",
             menu_keyboard(cfg, user)); return
    if not is_owner(user): return
    if data.startswith("tsub:"):
        _, action, sid = data.split(":")
        decide_task_sub(cfg, chat_id, int(sid), action == "approve"); return
    if data.startswith("deltask:"):
        tid = int(data.split(":")[1])
        for t in cfg["tasks"]:
            if t["id"] == tid: t["active"] = False
        save_cfg(cfg)
        send(chat_id, f"🗑 Task #{tid} removed.", admin_keyboard()); return
    if data.startswith("view:"):
        sid = int(data.split(":")[1])
        sub = next((x for x in cfg["submissions"] if x["id"] == sid), None)
        if sub: send_submission(chat_id, sub)
        else: send(chat_id, "❌ Not found", admin_keyboard())
        return
    parts = data.split(":")
    if parts[0] in ("btn", "txt") and len(parts) == 2:
        kind, key = parts
        cur = cfg["buttons"][key] if kind == "btn" else cfg["texts"][key]
        STATE[chat_id] = {"flow": "edit", "kind": kind, "key": key}
        send(chat_id, f"Current:\n<code>{esc(cur)}</code>\n\nSend new "
                      f"{'button name' if kind=='btn' else 'text'}: (/cancel to stop)",
             admin_keyboard())

def handle_message(cfg, msg):
    user = msg.get("from") or {}; chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    record_user(cfg, user, chat_id)
    owner = is_owner(user); state = STATE.get(chat_id) or {}
    buttons, texts = cfg["buttons"], cfg["texts"]

    if text == "/cancel":
        STATE.pop(chat_id, None)
        send(chat_id, "❌ Cancelled", admin_keyboard() if owner else menu_keyboard(cfg, user))
        return

    all_labels = set(ADMIN.values()) | set(buttons.values())
    if state.get("flow") in ("submit", "task_submit") and text not in all_labels \
            and not text.startswith("/"):
        task = None
        if state.get("flow") == "task_submit":
            task = next((t for t in cfg["tasks"] if t["id"] == state.get("task_id")), None)
        STATE.pop(chat_id, None)
        handle_submit(cfg, user, chat_id, msg, task=task); return
    if owner and state.get("flow") == "add_task_title" and text:
        STATE[chat_id] = {"flow": "add_task_desc", "title": text}
        send(chat_id, "📝 Send task description:", admin_keyboard()); return
    if owner and state.get("flow") == "add_task_desc" and text:
        task = {"id": (cfg["tasks"][-1]["id"] + 1 if cfg["tasks"] else 1),
                "title": state["title"], "desc": text, "active": True, "time": now_str()}
        cfg["tasks"].append(task); save_cfg(cfg); STATE.pop(chat_id, None)
        send(chat_id, f"✅ Task #{task['id']} added: {esc(task['title'])}", admin_keyboard())
        return
    if owner and state.get("flow") == "edit" and text:
        if state["kind"] == "btn": cfg["buttons"][state["key"]] = text
        else: cfg["texts"][state["key"]] = text
        save_cfg(cfg); STATE.pop(chat_id, None)
        send(chat_id, "✅ Saved!", admin_keyboard()); return

    if text.startswith("/start") or text == "/menu":
        STATE.pop(chat_id, None)
        send(chat_id, esc(texts["welcome"]), menu_keyboard(cfg, user)); return
    if text in ("/admin", "/panel"):
        if owner: send(chat_id, "👑 ADMIN PANEL", admin_keyboard())
        return

    if owner and text == ADMIN["panel"]:
        send(chat_id, "👑 ADMIN PANEL", admin_keyboard()); return
    if owner and text == ADMIN["back"]:
        send(chat_id, esc(texts["welcome"]), menu_keyboard(cfg, user)); return
    if owner and text == ADMIN["add_task"]:
        STATE[chat_id] = {"flow": "add_task_title"}
        send(chat_id, "➕ Send task title:", admin_keyboard()); return
    if owner and text == ADMIN["tasks_list"]:
        if not cfg["tasks"]:
            send(chat_id, "📋 No tasks yet.", admin_keyboard()); return
        lines = ["📋 <b>TASKS</b>"]; rows = []
        for t in cfg["tasks"]:
            lines.append(f"#{t['id']} {esc(t['title'])} · "
                         f"{'✅ active' if t.get('active', True) else '🗑 removed'}")
            if t.get("active", True):
                rows.append([{"text": f"🗑 Remove #{t['id']} {t['title']}",
                              "callback_data": f"deltask:{t['id']}", "style": "danger"}])
        send(chat_id, "\n".join(lines),
             {"inline_keyboard": rows} if rows else admin_keyboard()); return
    if owner and text == ADMIN["submissions"]:
        subs = list(reversed(cfg["submissions"][-10:]))
        if not subs:
            send(chat_id, "📥 No submissions yet.", admin_keyboard()); return
        lines = [f"📥 <b>Submissions: {len(cfg['submissions'])}</b>"]; rows = []
        for sub in subs:
            un = sub.get("username")
            lines.append(f"#{sub['id']} {esc(sub.get('name',''))} {('@'+esc(un)) if un else ''} "
                         f"· {sub['type']} · {esc(sub.get('status',''))}")
            rows.append([{"text": f"📥 #{sub['id']} {sub.get('name','')} ({sub['type']})",
                          "callback_data": f"view:{sub['id']}", "style": "primary"}])
        send(chat_id, "\n".join(lines), {"inline_keyboard": rows}); return
    if owner and text == ADMIN["edit_buttons"]:
        send(chat_id, "✏️ Choose button:", edit_list_keyboard("btn")); return
    if owner and text == ADMIN["edit_texts"]:
        send(chat_id, "📝 Choose text:", edit_list_keyboard("txt")); return
    if owner and text == ADMIN["users"]:
        lines = [f"👥 <b>Total users: {len(cfg['users'])}</b>"]
        for uid, u in cfg["users"].items():
            un = u.get("username")
            lines.append(f"• {esc(u.get('name',''))} {('@'+esc(un)) if un else ''} "
                         f"· UID <code>{uid}</code>")
        send(chat_id, "\n".join(lines), admin_keyboard()); return

    key = next((k for k, label in buttons.items() if text == label), None)
    if key == "submit":
        STATE[chat_id] = {"flow": "submit"}
        send(chat_id, esc(texts["submit"]), menu_keyboard(cfg, user)); return
    if key == "task": show_tasks(cfg, user, chat_id); return
    if key in ("support", "channel", "owner"):
        send(chat_id, esc(texts[key]), menu_keyboard(cfg, user)); return
    if not owner and submission_of(msg)[1]:
        handle_submit(cfg, user, chat_id, msg); return
    if text:
        send(chat_id, esc(texts["welcome"]), menu_keyboard(cfg, user))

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
