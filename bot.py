# -*- coding: utf-8 -*-
"""
SHERU CLUB — Telegram Bot (نسخة 2.0)
- مفتوح لأي حد يستخدمه من التليجرام (كل مستخدم له تشغيله وملفه الخاص)
- تشغيل متوازي (عدة حسابات في نفس الوقت) => أسرع بكتير
- أزرار جاهزة: تشغيل 50 حساب · عدد مخصص · السرعة · إيقاف · الحالة · ملف الحسابات
بايثون 3.8+ / المكتبة الوحيدة: requests
"""
import base64
import json
import os
import random
import string
import threading
import time
import traceback

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)


# ================== الإعدادات ==================
REF_CODE = os.environ.get("REF_CODE", "SHERUEF1583")
PASSWORD = os.environ.get("ACC_PASSWORD", "abomaher01157930219")
TASKS = int(os.environ.get("TASKS", "25"))          # مهام لكل حساب
ACCOUNTS = int(os.environ.get("ACCOUNTS", "50"))    # حسابات لكل تشغيل
WORKERS = int(os.environ.get("WORKERS", "6"))       # كام حساب شغال في نفس اللحظة
DELAY_MIN = 0.10                                    # تأخير بين المهام
DELAY_MAX = 0.35
POLL_STEP = 1.0                                     # كل قد إيه يسأل الموقع عن المهمة
WATCH_WAIT = 5.0                                    # مدة مشاهدة الإعلان
MAX_GLOBAL_WORKERS = 60                             # سقف عام لكل المستخدمين
# ==============================================

BASE = "https://sheruclub.xyz"
SB = "https://c--a5438fd7-f395-4cf8-a82b-3d01e3b73ffb-prod.lovable.cloud"
KEY = "sb_publishable_y4kfGw-bCW-Xs85H6PbiOw_EWWMotrN"
UA = ("Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")

FN = {
    "ticket": "3223c92a381356a84da6db9acedf23835f94c873e0c134bfe12b201f38d68d56",
    "list":   "147f9e35065a0fb4697a632948f7910114c97f0769eb32371f6ff948d48120e1",
    "start":  "94f51242367a60af05ceb07c5220c92a2d5264a60c20043976a89b7fab4eb8cd",
    "status": "283c1d88a7b04aa1796e29fdae73b839f4e4e9fa03ad9d2b0709ff76ade6f3ca",
    "claim":  "e86a0aecee71935022330abeac12fc1ca2f65fe85fc2f553ce85184926108780",
}

DEFAULT_TOKEN = "9109402053:AAGUU-jQfyDAScvkOWboMXlMvfsi6kcTies"


# ================== التوكن ==================
def load_token():
    t = (os.environ.get("BOT_TOKEN") or "").strip()
    if t:
        return t
    for name in ("token.txt", ".env"):
        p = os.path.join(HERE, name)
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("BOT_TOKEN="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
                    if name == "token.txt":
                        return line
        except Exception:
            pass
    return DEFAULT_TOKEN


TOKEN = load_token()
API = "https://api.telegram.org/bot%s/" % TOKEN


# ================== تيليجرام ==================
def tg(method, **params):
    try:
        r = requests.post(API + method, json=params, timeout=40)
        return r.json()
    except Exception:
        return {"ok": False}


def send(chat_id, text, kb=None):
    params = {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
              "disable_web_page_preview": True}
    if kb is not None:
        params["reply_markup"] = kb
    res = tg("sendMessage", **params)
    if not res.get("ok"):
        params.pop("parse_mode", None)
        res = tg("sendMessage", **params)
    return res


def send_doc(chat_id, path, caption=""):
    try:
        with open(path, "rb") as f:
            r = requests.post(API + "sendDocument",
                              data={"chat_id": chat_id, "caption": caption},
                              files={"document": f}, timeout=120)
        return r.json().get("ok", False)
    except Exception:
        return False


MAIN_KB = {
    "keyboard": [
        [{"text": "▶️ تشغيل 50 حساب"}],
        [{"text": "🔢 عدد مخصص"}, {"text": "⚡ السرعة"}],
        [{"text": "⏹ إيقاف"}, {"text": "📊 الحالة"}],
        [{"text": "📄 ملف الحسابات"}],
    ],
    "resize_keyboard": True,
    "is_persistent": True,
}


# ================== ترميز/فك ترميز ==================
def enc(data):
    keys, vals = [], []
    for k, v in data.items():
        keys.append(k)
        if isinstance(v, bool):
            vals.append({"t": 2, "s": 2 if v else 3})
        elif isinstance(v, (int, float)):
            vals.append({"t": 0, "s": v})
        else:
            vals.append({"t": 1, "s": str(v)})
    node = {"t": 10, "i": 0, "p": {"k": ["data"], "v": [
        {"t": 10, "i": 1, "p": {"k": keys, "v": vals}, "o": 0}]}, "o": 0}
    return {"t": node, "f": 127, "m": []}


def dec(node):
    if isinstance(node, list):
        return [dec(x) for x in node]
    if not isinstance(node, dict):
        return node
    if node.get("t") == 9 and "a" in node:
        return [dec(x) for x in node["a"]]
    if "p" in node and isinstance(node["p"], dict) and "v" in node["p"]:
        out = {}
        for k, v in zip(node["p"].get("k", []), node["p"].get("v", [])):
            out[k] = dec(v)
        return out
    if node.get("t") == 2 and "s" in node:
        return node["s"] == 2
    if node.get("t") == 2:
        return False
    if "s" in node:
        return node["s"]
    return None


def call(s, name, payload=None, tries=3):
    url = BASE + "/_serverFn/" + FN[name]
    for attempt in range(tries):
        try:
            if name == "list":
                r = s.get(url, timeout=25)
            else:
                r = s.post(url, json=enc(payload or {}), timeout=25)
            if r.status_code != 200:
                time.sleep(0.7 + attempt)
                continue
            data = dec(r.json())
            err = data.get("error")
            if err:
                return None, err
            return data.get("result"), None
        except Exception as e:
            if attempt == tries - 1:
                return None, str(e)
            time.sleep(0.7 + attempt)
    return None, "network"


# ================== أدوات الموقع ==================
def rnd(n, chars=string.ascii_lowercase + string.digits):
    return "".join(random.choice(chars) for _ in range(n))


def make_identity():
    return {
        "name": "z" + rnd(5),
        "email": "zaka" + rnd(10) + "@gmail.com",
        "pass": PASSWORD,
    }


def new_session():
    s = requests.Session()
    s.headers.update({
        "User-Agent": UA, "Origin": BASE,
        "Referer": BASE + "/auth", "Accept": "application/json",
        "Connection": "keep-alive",
    })
    try:
        s.get(BASE + "/auth", timeout=20)
    except Exception:
        pass
    return s


def register(s, acc):
    res, err = call(s, "ticket", {"email": acc["email"]})
    if err or not res or not res.get("ticket"):
        return None, "ticket: %s" % (err or "no ticket")
    ticket = res["ticket"]

    body = {
        "email": acc["email"], "password": acc["pass"],
        "data": {"name": acc["name"], "referral_code": REF_CODE,
                 "terms_accepted": True, "browser_registration_ticket": ticket},
    }
    last = ""
    for _ in range(3):
        try:
            r = s.post(SB + "/auth/v1/signup?redirect_to=https%3A%2F%2Fsheruclub.xyz",
                       json=body, timeout=35,
                       headers={"apikey": KEY, "Content-Type": "application/json"})
            j = r.json()
            if j.get("access_token"):
                acc["access_token"] = j["access_token"]
                acc["refresh_token"] = j.get("refresh_token", "")
                s.headers.update({"Authorization": "Bearer " + j["access_token"],
                                  "apikey": KEY})
                return j, None
            msg = (j.get("msg") or j.get("error_description")
                   or j.get("message") or str(j)[:150])
            last = msg
            if "already" in msg.lower() or "registered" in msg.lower():
                return None, "الحساب موجود بالفعل"
            time.sleep(1.2)
        except Exception as e:
            last = str(e)
            time.sleep(1.2)
    return None, "signup فشل: %s" % last[:80]


def profile(s):
    try:
        tok = s.headers.get("Authorization", "").replace("Bearer ", "")
        payload = tok.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        uid = json.loads(base64.urlsafe_b64decode(payload))["sub"]
        r = s.get(SB + "/rest/v1/profiles?select=*&id=eq.%s" % uid, timeout=25,
                  headers={"apikey": KEY, "Authorization": "Bearer " + tok})
        j = r.json()
        if isinstance(j, list) and j:
            return j[0]
    except Exception:
        pass
    return {}


def wallet(s):
    try:
        r = s.post(SB + "/rest/v1/rpc/get_wallet", json={}, timeout=25,
                   headers={"apikey": KEY,
                            "Authorization": s.headers.get("Authorization", "")})
        j = r.json()
        if isinstance(j, list) and j:
            return j[0]
    except Exception:
        pass
    return {}


def run_tasks(s, total, stop_ev):
    """ينفّذ مهام الحساب. بيرجع (عدد المهام، الربح، الخطأ)"""
    ads, err = call(s, "list")
    if err or ads is None:
        return 0, 0.0, "list: %s" % err
    todo = [a for a in ads if a.get("status") != "completed"]
    done, earned = 0, 0.0

    for a in todo[:total]:
        if stop_ev.is_set():
            break
        idx = a.get("index")
        reward = a.get("reward", 0)
        res, err = call(s, "start", {"index": idx})
        if err or not res or not res.get("session"):
            time.sleep(0.4)
            res, err = call(s, "start", {"index": idx})
            if err or not res or not res.get("session"):
                continue
        sid = res["session"]["id"]

        eligible = False
        deadline = time.time() + 30
        # نستنى مدة المشاهدة المطلوبة الأول، وبعدها نسأل بسرعة
        if stop_ev.wait(WATCH_WAIT):
            break
        while time.time() < deadline:
            st, err = call(s, "status", {"sessionId": sid})
            if st and st.get("eligible") is True:
                eligible = True
                break
            if st and st.get("claimed") is True:
                break
            if stop_ev.wait(POLL_STEP):
                break
        if not eligible:
            continue

        res, err = call(s, "claim", {"sessionId": sid})
        if err or not res:
            continue

        got = res.get("reward", reward) if isinstance(res, dict) else reward
        done += 1
        earned += float(got or 0)
        time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

    return done, earned, None


def save(path, acc, done, earned, bal):
    line = ("%s | %s | %s | %s | مهام %s | +$%.2f | رصيد $%s\n" %
            (time.strftime("%Y-%m-%d %H:%M"), acc["name"], acc["email"],
             acc["pass"], done, earned, bal))
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


# ================== عامل التشغيل (متوازي) ==================
GLOBAL_SEM = threading.BoundedSemaphore(MAX_GLOBAL_WORKERS)
JOBS = {}
JOBS_LOCK = threading.Lock()


class Job(threading.Thread):
    def __init__(self, chat_id, accounts, tasks, workers):
        super().__init__(daemon=True)
        self.chat_id = chat_id
        self.total = max(1, int(accounts))
        self.tasks = max(1, int(tasks))
        self.workers = max(1, min(12, int(workers)))
        self.stop_ev = threading.Event()
        self.lock = threading.Lock()
        self.next_n = 1
        self.save_file = os.path.join(DATA, "accounts_%s.txt" % chat_id)
        self.dead = False
        self.stat = {
            "running": False, "total": self.total, "index": 0,
            "ok": 0, "failed": 0, "tasks": 0, "earned": 0.0,
            "started": 0, "last": "", "balance_last": 0.0,
            "stop_requested": False,
        }

    # ---------- أدوات ----------
    def notify(self, text):
        send(self.chat_id, text)

    def st_set(self, **kw):
        with self.lock:
            self.stat.update(kw)

    def st_get(self):
        with self.lock:
            return dict(self.stat)

    # ---------- العامل ----------
    def _worker(self):
        while not self.stop_ev.is_set():
            with self.lock:
                if self.next_n > self.total:
                    return
                n = self.next_n
                self.next_n += 1
            self._one(n)

    def _one(self, n):
        if self.stop_ev.is_set():
            return
        started_ok = False
        try:
            acc = make_identity()
            s = new_session()
            j, err = register(s, acc)
            if err:
                raise RuntimeError(err)
            started_ok = True

            w = wallet(s)
            start_bal = float(w.get("balance", 0) or 0)

            GLOBAL_SEM.acquire()
            try:
                done, earned, terr = run_tasks(s, self.tasks, self.stop_ev)
            finally:
                GLOBAL_SEM.release()

            time.sleep(0.6)
            w = wallet(s)
            bal = float(w.get("balance", 0) or 0)
            save(self.save_file, acc, done, earned, bal)

            cur = self.st_get()
            self.st_set(ok=cur["ok"] + 1,
                        tasks=cur["tasks"] + done,
                        earned=round(cur["earned"] + earned, 2),
                        balance_last=bal,
                        last="%s · %d مهمة · +$%.2f · رصيد $%.2f"
                             % (acc["email"], done, earned, bal))
            self.notify("🏁 <b>%d/%d</b> — <code>%s</code>\n"
                        "📋 مهام: %d/%d\n"
                        "💰 كسب: <b>$%.2f</b>\n"
                        "🏦 الرصيد: <b>$%.2f</b>"
                        % (n, self.total, acc["email"], done, self.tasks, earned, bal))
        except Exception as e:
            cur = self.st_get()
            self.st_set(failed=cur["failed"] + 1, last="فشل: %s" % str(e)[:120])
            self.notify("❌ <b>حساب %d/%d فشل</b>\n<code>%s</code>"
                        % (n, self.total, str(e)[:150]))
            time.sleep(0.8)
        finally:
            cur = self.st_get()
            self.st_set(index=min(self.total, cur["ok"] + cur["failed"]))

    # ---------- نبض الحالة ----------
    def _heartbeat(self):
        last_n = 0
        while not self.stop_ev.is_set():
            if self.stop_ev.wait(60):
                return
            st = self.st_get()
            if not st["running"]:
                return
            if st["index"] != last_n:
                last_n = st["index"]
                el = int(time.time() - (st["started"] or time.time()))
                self.notify("📊 شغال — خلص <b>%d/%d</b> · مهام <b>%d</b> · "
                            "ربح <b>$%.2f</b> · مضى %d دقيقة"
                            % (min(st["ok"] + st["failed"], self.total),
                               self.total, st["tasks"], st["earned"], el // 60))

    # ---------- التشغيل ----------
    def run(self):
        self.st_set(running=True, total=self.total, index=0, ok=0, failed=0,
                    tasks=0, earned=0.0, started=time.time(), last="",
                    stop_requested=False)
        threading.Thread(target=self._heartbeat, daemon=True).start()
        workers = []
        for _ in range(min(self.workers, self.total)):
            t = threading.Thread(target=self._worker, daemon=True)
            t.start()
            workers.append(t)
        for t in workers:
            t.join()

        cur = self.st_get()
        el = int(time.time() - (cur["started"] or time.time()))
        stopped = self.stop_ev.is_set()
        self.st_set(running=False, stop_requested=stopped)
        head = "⏹ <b>وقفت التشغيل</b>" if stopped else "🎉 <b>خلص التشغيل</b>"
        self.notify("%s\n\n"
                    "✅ حسابات ناجحة: <b>%d</b>\n"
                    "❌ فاشلة: <b>%d</b>\n"
                    "📋 إجمالي المهام: <b>%d</b>\n"
                    "💰 إجمالي الربح: <b>$%.2f</b>\n"
                    "⏱ الوقت: %d دقيقة"
                    % (head, cur["ok"], cur["failed"], cur["tasks"],
                       cur["earned"], max(1, el // 60)))
        if os.path.exists(self.save_file) and os.path.getsize(self.save_file) > 0:
            send_doc(self.chat_id, self.save_file, "📄 حسابات التشغيل ده")
        with JOBS_LOCK:
            if JOBS.get(self.chat_id) is self:
                JOBS.pop(self.chat_id, None)

    def stop(self):
        self.stop_ev.set()


# ================== نص الحالة ==================
def status_text(chat_id):
    job = JOBS.get(chat_id)
    if not job or not job.stat["running"]:
        lines = ["😴 <b>مش شغال دلوقتي</b>", ""]
        if job:
            st = job.st_get()
            if st["total"]:
                el = int(time.time() - (st["started"] or time.time()))
                lines += ["آخر تشغيل:",
                          "✅ ناجح: %d · ❌ فاشل: %d" % (st["ok"], st["failed"]),
                          "📋 مهام: %d · 💰 ربح: <b>$%.2f</b>" % (st["tasks"], st["earned"]),
                          "⏱ أخد: %d دقيقة" % max(1, el // 60), ""]
                if st["last"]:
                    lines.append("آخر حساب: <code>%s</code>" % st["last"])
                    lines.append("")
        lines.append("دوس <b>▶️ تشغيل 50 حساب</b> تبدأ.")
        return "\n".join(lines)

    st = job.st_get()
    el = int(time.time() - (st["started"] or time.time()))
    finished = st["ok"] + st["failed"]
    pct = int(finished * 100 / max(1, st["total"]))
    return ("🏃 <b>شغال دلوقتي</b> (%d حسابات في نفس الوقت)\n\n"
            "📊 خلص: <b>%d/%d</b> (%d%%)\n"
            "✅ ناجح: %d · ❌ فاشل: %d\n"
            "📋 مهام: %d\n💰 ربح: <b>$%.2f</b>\n"
            "⏱ مضى: %d دقيقة\n\n"
            "⏹ تقدر توقف في أي وقت." %
            (job.workers, finished, st["total"], pct, st["ok"], st["failed"],
             st["tasks"], st["earned"], el // 60))


def speed_text(chat_id):
    job = JOBS.get(chat_id)
    w = job.workers if job else WORKERS
    return ("⚡ <b>السرعة الحالية: %d حسابات في نفس الوقت</b>\n\n"
            "كل ما الرقم يزيد البوت يخلص أسرع، بس خلي بالك إن الرقم الكبير "
            "أوي ممكن يخلي الموقع يرفض بعض الحسابات.\n\n"
            "• 1 = بطيء بس أأمن (حساب ورا حساب)\n"
            "• 6 = المتوسط (المستحسن) ⭐\n"
            "• 10-12 = أسرع حاجة\n\n"
            "ابعتلي رقم من 1 لـ 12 وأنا أظبطه." % w)


WELCOME = (
    "👋 <b>بوت SHERU CLUB</b>\n\n"
    "بيسجل حسابات جديدة بكود الدعوة <code>%s</code> وبعدين ينفّذ المهام اليومية "
    "على كل حساب، ويحفظ الإيميل والباسورد في ملف.\n\n"
    "▶️ <b>تشغيل 50 حساب</b> — 50 حساب × %d مهمة، وبعدها يقف لوحده\n"
    "🔢 <b>عدد مخصص</b> — تكتب العدد اللي عايزه\n"
    "⚡ <b>السرعة</b> — كام حساب يشتغل في نفس الوقت\n"
    "📊 <b>الحالة</b> — تشوف وصل لفين\n"
    "⏹ <b>إيقاف</b> — يوقف فورًا\n"
    "📄 <b>ملف الحسابات</b> — يبعتلك كل حساباتك\n\n"
    "البوت <b>مفتوح للكل</b> — كل واحد له تشغيله وملفه لوحده، وتقدر تستخدمه "
    "من أي حساب تلجرام من غير ما تسيب الموبايل مفتوح."
) % (REF_CODE, TASKS)


AWAIT = {}  # chat_id -> "count" | "speed"


def start_job(chat_id, accs, tks, workers):
    with JOBS_LOCK:
        cur = JOBS.get(chat_id)
        if cur and cur.stat["running"]:
            return None
        job = Job(chat_id, accs, tks, workers)
        JOBS[chat_id] = job
    job.start()
    return job


def handle(update):
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = (msg.get("chat") or {}).get("id")
    text = (msg.get("text") or "").strip()
    if not chat_id:
        return

    low = text.lower()
    await_kind = AWAIT.get(chat_id)

    # ---------- إدخال العدد ----------
    if await_kind in ("count", "speed") and not low.startswith("/"):
        if text in ("إلغاء", "الغاء", "cancel"):
            AWAIT.pop(chat_id, None)
            send(chat_id, "تم الإلغاء.", MAIN_KB)
            return
        if await_kind == "speed":
            if not text.isdigit():
                send(chat_id, "ابعت رقم من 1 لـ 12، أو اكتب إلغاء.")
                return
            w = max(1, min(12, int(text)))
            AWAIT.pop(chat_id, None)
            job = JOBS.get(chat_id)
            if job:
                job.workers = w
            send(chat_id, "✅ السرعة بقت <b>%d حسابات في نفس الوقت</b>.\n"
                          "هتطبق من التشغيل الجاي." % w, MAIN_KB)
            return
        parts = [p for p in text.replace("×", " ").replace("x", " ")
                 .replace("،", " ").split() if p]
        nums = [int(p) for p in parts if p.isdigit()]
        if not nums:
            send(chat_id, "مش فاهم. ابعت رقم صحيح زي 10، أو اكتب إلغاء.")
            return
        accs = max(1, min(500, nums[0]))
        tks = max(1, min(25, nums[1])) if len(nums) > 1 else TASKS
        AWAIT.pop(chat_id, None)
        job = start_job(chat_id, accs, tks, WORKERS)
        if not job:
            send(chat_id, "⚠️ فيه تشغيل شغال بالفعل. استنى يخلص أو دوس ⏹ إيقاف.",
                 MAIN_KB)
            return
        send(chat_id, "🚀 <b>بدأت</b>\n%d حساب × %d مهمة\n"
                      "⚡ %d حسابات في نفس الوقت\n"
                      "كود الدعوة: <code>%s</code>"
             % (accs, tks, job.workers, REF_CODE), MAIN_KB)
        return

    if low.startswith("/start"):
        send(chat_id, WELCOME, MAIN_KB)
        return

    if text in ("▶️ تشغيل 50 حساب", "/run", "تشغيل", "run"):
        job = start_job(chat_id, ACCOUNTS, TASKS, WORKERS)
        if not job:
            send(chat_id, "⚠️ فيه تشغيل شغال بالفعل. استنى يخلص أو دوس ⏹ إيقاف.",
                 MAIN_KB)
            return
        send(chat_id, "🚀 <b>بدأت</b>\n%d حساب × %d مهمة\n"
                      "⚡ %d حسابات في نفس الوقت\n"
                      "كود الدعوة: <code>%s</code>\n\n"
                      "هبعتلك تحديث كل شوية. تقدر تقفل التليجرام عادي."
             % (ACCOUNTS, TASKS, job.workers, REF_CODE), MAIN_KB)
        return

    if text in ("🔢 عدد مخصص", "/custom", "عدد مخصص"):
        AWAIT[chat_id] = "count"
        send(chat_id, "🔢 ابعتلي عدد الحسابات اللي عايزها (مثال: 10)\n"
                      "وتقدر تكتب العدد والمهام مع بعض: <code>10 25</code>\n"
                      "للإلغاء اكتب: إلغاء")
        return

    if text in ("⚡ السرعة", "/speed", "السرعة", "سرعة"):
        AWAIT[chat_id] = "speed"
        send(chat_id, speed_text(chat_id))
        return

    if text in ("⏹ إيقاف", "/stop", "ايقاف", "إيقاف", "stop"):
        job = JOBS.get(chat_id)
        if not job or not job.stat["running"]:
            send(chat_id, "مفيش تشغيل شغال دلوقتي.", MAIN_KB)
            return
        job.stop()
        send(chat_id, "⏹ بوّقت بعد الحسابات اللي شغالة... ثانيتين.", MAIN_KB)
        return

    if text in ("📊 الحالة", "/status", "حالة"):
        send(chat_id, status_text(chat_id), MAIN_KB)
        return

    if text in ("📄 ملف الحسابات", "/file", "ملف"):
        p = os.path.join(DATA, "accounts_%s.txt" % chat_id)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            send_doc(chat_id, p, "📄 كل حساباتك")
        else:
            send(chat_id, "لسه مفيش حسابات اتعملت.", MAIN_KB)
        return

    if low.startswith("/"):
        send(chat_id, WELCOME, MAIN_KB)
        return

    send(chat_id, "دوس على الأزرار تحت 👇", MAIN_KB)


def main():
    if not TOKEN:
        print("NO TOKEN", flush=True)
        return
    try:
        r = requests.get(API + "getMe", timeout=20).json()
        print("TOKEN OK:", (r.get("result") or {}).get("username"), flush=True)
    except Exception:
        pass
    try:
        requests.post(API + "deleteWebhook", json={"drop_pending_updates": False},
                      timeout=20)
    except Exception:
        pass
    print("BOT STARTED", flush=True)
    offset = 0
    while True:
        try:
            r = requests.get(API + "getUpdates",
                             params={"offset": offset, "timeout": 25,
                                     "allowed_updates": '["message"]'},
                             timeout=60).json()
            if not r.get("ok"):
                desc = (r.get("description") or "").lower()
                print("TG ERR:", r.get("description"), flush=True)
                time.sleep(3 if "conflict" not in desc else 8)
                continue
            for up in r.get("result", []):
                offset = up["update_id"] + 1
                try:
                    handle(up)
                except Exception:
                    traceback.print_exc()
        except Exception:
            time.sleep(2)


if __name__ == "__main__":
    main()
