import sys

# Render ke logs me prints turant dikhein (warna buffer me atke rehte hain)
try:
    sys.stdout.reconfigure(line_buffering=True)
    sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass

import threading
import asyncio
import hashlib
import hmac
import io
import json
import os
import random
import re
import time
import datetime
from urllib.parse import quote
import requests
import telebot
from telebot import types
from telethon import TelegramClient
from telethon.sessions import StringSession

# ===================== CONFIG (TESTING VALUES) =====================
API_ID = int(os.environ.get('API_ID', ''))
API_HASH = os.environ.get('API_HASH', '')
SESSION_STR = os.environ.get('SESSION_STR', '')
BOT_TOKEN = os.environ.get('BOT_TOKEN', '')
OWNER_ID = int(os.environ.get('OWNER_ID', ''))

# Target Bot
TARGET_BOT = os.environ.get('TARGET_BOT', '@payxstarbot')

# Branding
BRAND = "@ModAppsKing"
MAIN_BOT_NAME = "@Faphouse_King_Bot"

# Custom Links
TERAPLAY_LINK = "https://play.google.com/store/apps/details?id=in.shadowlink.anyplay"
PLAN_LINK = "https://t.me/R0Y4L_KING"
PORT = int(os.environ.get('PORT', '8080'))

# Delivered video kitni der baad delete ho (seconds). 0 = kabhi delete nahi.
AUTO_DELETE_SECONDS = int(os.environ.get('AUTO_DELETE_SECONDS', '3600'))
# Ek download job max itne second chal sakti hai (uske baad timeout)
JOB_TIMEOUT_SEC = int(os.environ.get('JOB_TIMEOUT_SEC', '2700'))
# Jab tak target bot progress bhej raha hai, tab tak wait karo.
# Sirf itne second tak koi activity na ho to timeout.
INACTIVITY_TIMEOUT_SEC = int(os.environ.get('INACTIVITY_TIMEOUT_SEC', '420'))

# Har delivery ke baad owner ko 1 line status (thumbnail laga ya nahi)
DELIVERY_ALERTS = os.environ.get('DELIVERY_ALERTS', '0') == '1'
# Owner ko user ki delivered video ka preview copy bhi bhejo (thumbnail check karne ke liye)
DELIVERY_PREVIEW = os.environ.get('DELIVERY_PREVIEW', '0') == '1'

# ---- Premium / payment (UPI only, koi crypto nahi) ----
UPI_ID = os.environ.get('UPI_ID', 'modappsking@nyes')
UPI_NAME = os.environ.get('UPI_NAME', 'ModAppsKing')
SUPPORT_LINK = os.environ.get('SUPPORT_LINK', 'https://t.me/ModAppsKing')
# Payment reject hone par user ko yahi link dikhta hai
HELP_LINK = os.environ.get('HELP_LINK', 'https://t.me/R0Y4L_KING')
SUPPORT_CHANNEL = os.environ.get('SUPPORT_CHANNEL', '@ModAppsKing')

# ---- Force join (bot ko channel me admin banana zaroori hai) ----
FORCE_JOIN = os.environ.get('FORCE_JOIN', '1') == '1'
FORCE_JOIN_CHANNEL = os.environ.get('FORCE_JOIN_CHANNEL', '@modappsking')
FORCE_JOIN_URL = os.environ.get('FORCE_JOIN_URL', 'https://t.me/modappsking')
FORCE_JOIN_TITLE = os.environ.get('FORCE_JOIN_TITLE', 'MOD APPS KING')

# Welcome / join screen ki photo
WELCOME_IMG_URL = os.environ.get(
    'WELCOME_IMG_URL',
    'https://i.ibb.co/QvV2cKGq/IMG-20261229-011706-012.jpg',
)

# Auto-delete ke baad bhejne wali 'deleted' image
DELETED_PIC_URL = os.environ.get(
    'DELETED_PIC_URL',
    'https://raw.githubusercontent.com/R0Y4L-KING/Useless/main/deleted.jpg',
)

# Free users ke liye rozana download limit. 0 = unlimited (koi rok nahi)
FREE_DAILY_LIMIT = int(os.environ.get('FREE_DAILY_LIMIT', '0'))

# ---- Ads verification (shortener) ----
# API key Render ke env me daalo: SHORTENER_API_KEY
SHORTENER_ENDPOINT = os.environ.get('SHORTENER_ENDPOINT', 'https://shortxlinks.com/api')
SHORTENER_API_KEY = os.environ.get('SHORTENER_API_KEY', '')
# Anti-bypass gateway: apna public URL (Render URL). Set hone par bot apna
# /r/<token> link deta hai, shortener link user ko kabhi nahi dikhta.
PUBLIC_URL = os.environ.get('PUBLIC_URL', '').rstrip('/')
VERIFY_LINK_MODE = os.environ.get('VERIFY_LINK_MODE', 'page_first').strip().lower()
FREE_TRIAL_DOWNLOADS = int(os.environ.get('FREE_TRIAL_DOWNLOADS', '3'))
ADS_REWARD_DOWNLOADS = int(os.environ.get('ADS_REWARD_DOWNLOADS', '5'))
# Verify ke baad kitne minute unlimited downloads
ADS_REWARD_MINUTES = int(os.environ.get('ADS_REWARD_MINUTES', '60'))
VERIFY_TOKEN_TTL_MIN = int(os.environ.get('VERIFY_TOKEN_TTL_MIN', '60'))

# Premium data: MongoDB (recommended) ya local JSON file
MONGODB_URI = os.environ.get('MONGODB_URI', '')
DB_PATH = os.environ.get('DB_PATH', 'premium_db.json')

# UPI payment page (hosted QR page)
PREMIUM_BANNER_URL = os.environ.get(
    'PREMIUM_BANNER_URL',
    'https://raw.githubusercontent.com/R0Y4L-KING/Useless/main/premium_banner.jpg',
)
# 'Scan to Pay' wala QR image
SCAN_QR_URL = os.environ.get(
    'SCAN_QR_URL',
    'https://raw.githubusercontent.com/R0Y4L-KING/save-restricted-bot/main/assets/upi_qr.png',
)

LIFETIME_DAYS = 36500

# Prices yahan badal sakte ho — bas price/days/label update karo
PLANS = {
    "p15": {"price": 30, "days": 15, "label": "15 Days — ₹30"},
    "p1m": {"price": 50, "days": 30, "label": "1 Month — ₹50"},
    "p2m": {"price": 90, "days": 60, "label": "2 Months — ₹90"},
    "p3m": {"price": 120, "days": 90, "label": "3 Months — ₹120 (Save 20%)"},
}

# Verification screen ka tutorial link
TUT_VID = os.environ.get('TUT_VID', 'https://t.me/H0W_2_USE/85')


def _validity_text(days):
    days = int(days)
    if days >= LIFETIME_DAYS:
        return "Lifetime"
    if days >= 30 and days % 30 == 0:
        months = days // 30
        return "1 Month" if months == 1 else f"{months} Months"
    return f"{days} days"


def _expiry_text(until, days):
    if int(days) >= LIFETIME_DAYS:
        return "Lifetime access — kabhi expire nahi hoga"
    return f"{_ist(until)} tak"


def _plan_line(until):
    if until is None:
        return "🆓 Free"
    if (until - _now()).days > 3650:
        return "💎 Premium (Lifetime)"
    return f"💎 Premium ({until.strftime('%d %b %Y')} tak)"

# ---- Razorpay (auto payment detection) ----
# Dono keys set hain to payment AUTOMATIC verify hota hai (webhook + polling).
# Keys nahi hain to bot purane manual flow (UPI QR + UTR approval) pe chalta hai.
RAZORPAY_KEY_ID = os.environ.get('RAZORPAY_KEY_ID', '')
RAZORPAY_KEY_SECRET = os.environ.get('RAZORPAY_KEY_SECRET', '')
RAZORPAY_WEBHOOK_SECRET = os.environ.get('RAZORPAY_WEBHOOK_SECRET', '')
AUTO_VERIFY = bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)
RAZORPAY_API = "https://api.razorpay.com/v1"
# Order kitni der tak poll kare (20 sec interval)
PAYMENT_WATCH_MINUTES = int(os.environ.get('PAYMENT_WATCH_MINUTES', '20'))
# ===================================================================

bot = telebot.TeleBot(BOT_TOKEN)

# Callback answer kabhi exception na de — warna button tap hone par kuch
# hota dikh nahi (purana query timeout ho jaati hai).
_real_answer_callback = bot.answer_callback_query


def _safe_answer_callback(callback_query_id, text=None, show_alert=False, **kwargs):
    try:
        return _real_answer_callback(
            callback_query_id, text=text, show_alert=show_alert, **kwargs
        )
    except Exception as e:
        print(f"[callback] answer fail: {e}")


bot.answer_callback_query = _safe_answer_callback

try:
    _detected_username = bot.get_me().username
    print(f"Bot Username detected as: @{_detected_username}")
except Exception as e:
    print(f"Error fetching bot username: {e}")
    _detected_username = ""

# BOT_USERNAME env set hai to wahi use hoga (status + deep links dono ke liye)
_env_username = os.environ.get('BOT_USERNAME', '').strip().lstrip('@')
if _env_username:
    MAIN_BOT_USERNAME = f"@{_env_username}"
    print(f"BOT_USERNAME env se: {MAIN_BOT_USERNAME}")
elif _detected_username:
    MAIN_BOT_USERNAME = f"@{_detected_username}"
else:
    MAIN_BOT_USERNAME = "@YourBotUsername"

# Bot ki numeric id — username galat/miss ho to bhi userbot entity resolve kar le
try:
    BOT_ID = int(bot.get_me().id)
except Exception:
    BOT_ID = 0

loop = asyncio.new_event_loop()
client = TelegramClient(StringSession(SESSION_STR), API_ID, API_HASH, loop=loop)

processing_lock = threading.Lock()
user_requests = {}

# ================= LOADING ANIMATION (spinner) =================
# Ping-pong progress bar — message edit karke animate hoti hai
BAR_FRAMES = [
    "▰▱▱▱▱▱▱▱",
    "▰▰▱▱▱▱▱▱",
    "▰▰▰▱▱▱▱▱",
    "▰▰▰▰▱▱▱▱",
    "▰▰▰▰▰▱▱▱",
    "▰▰▰▰▰▰▱▱",
    "▰▰▰▰▰▰▰▱",
    "▰▰▰▰▰▰▰▰",
    "▱▰▰▰▰▰▰▰",
    "▱▱▰▰▰▰▰▰",
    "▱▱▱▰▰▰▰▰",
    "▱▱▱▱▰▰▰▰",
    "▱▱▱▱▱▰▰▰",
    "▱▱▱▱▱▱▰▰",
    "▱▱▱▱▱▱▱▰",
]

# Target bot ke exact stages — user ko wahi process dikhta hai
# Loading screen: koi fake "Downloading/Uploading" ya fake % nahi — sirf
# indeterminate bar + elapsed time. Jaise hi target bot apna asli progress
# bhejta hai (Downloading 33% / Uploading 78%), wahi jaisa hai waisa dikhta hai.
BAR_LEN = 22


def _waiting_bar(pos):
    """Indeterminate bar — block aage-peeche chalta hai."""
    bar = ["▒"] * BAR_LEN
    for i in range(4):
        bar[(pos + i) % BAR_LEN] = "█"
    return "".join(bar)


def _waiting_text(elapsed, pos=0):
    """Shuru me bas ek line. Uske baad target bot jo bhejta hai wahi dikhta hai."""
    return "📥 Downloading video"


_spinners = {}
_spinners_lock = threading.Lock()


def start_spinner(chat_id, message_id, interval=2.0):
    """Message ko target bot jaisi progress animation me badalta rehta hai."""
    stop_event = threading.Event()
    key = (chat_id, message_id)

    with _spinners_lock:
        old = _spinners.get(key)
        if old:
            old.set()
        _spinners[key] = stop_event

    started = time.time()

    def animate():
        pos = 0
        last_sent = None
        while not stop_event.is_set():
            secs = int(time.time() - started)
            pos += 1
            text = _waiting_text(secs, pos)
            if text == last_sent:
                stop_event.wait(interval)
                continue
            last_sent = text
            try:
                bot.edit_message_text(
                    text,
                    chat_id=chat_id,
                    message_id=message_id,
                    parse_mode="Markdown",
                )
            except Exception:
                pass
            stop_event.wait(interval)
        with _spinners_lock:
            if _spinners.get(key) is stop_event:
                _spinners.pop(key, None)

    threading.Thread(target=animate, daemon=True).start()


def stop_spinner(chat_id, message_id):
    with _spinners_lock:
        ev = _spinners.pop((chat_id, message_id), None)
    if ev:
        ev.set()


def _edit(chat_id, message_id, text, reply_markup=None, parse_mode="Markdown"):
    """Spinner rok kar message edit karta hai (ek hi jagah se saare updates)."""
    stop_spinner(chat_id, message_id)
    try:
        bot.edit_message_text(
            text=text,
            chat_id=chat_id,
            message_id=message_id,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
        )
    except Exception as e:
        print(f"[edit] {e}")


# ================= CAPTION HELPERS =================
def _human_size(num):
    if not num:
        return None
    num = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num < 1024 or unit == "TB":
            return f"{int(num)} B" if unit == "B" else f"{num:.2f} {unit}"
        num /= 1024.0


def _human_duration(seconds):
    if not seconds:
        return None
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h and m == 0 and s == 0:
        return "1 hour" if h == 1 else f"{h} hours"
    if h:
        return f"{h}h {m}m {s}s"
    if m:
        return f"{m}m {s}s"
    return f"{s}s"


def _extract_title(sent):
    """Target bot ke caption se video ka naam nikalo."""
    cap = getattr(sent, "caption", None) or ""
    if not cap:
        return ""

    for line in cap.splitlines():
        line = line.strip()
        if not line:
            continue
        low = line.lower()
        if "name:" in low:
            return line.split(":", 1)[1].strip()
        if line.startswith("📁"):
            return line.replace("📁", "").strip().lstrip(":").strip()
    return ""


def build_video_caption(sent):
    """Caption: Name + Size + Duration ek copy-able block me, phir note + brand."""
    size = dur = None
    if getattr(sent, "video", None):
        size = getattr(sent.video, "file_size", None)
        dur = getattr(sent.video, "duration", None)
    elif getattr(sent, "document", None):
        size = getattr(sent.document, "file_size", None)
        dur = getattr(sent.document, "duration", None)

    title = _extract_title(sent)

    lines = []
    if title:
        lines.append(f"📁 Name: {title}")
    size_txt = _human_size(size)
    if size_txt:
        lines.append(f"⚖️ Size: {size_txt}")
    dur_txt = _human_duration(dur)
    if dur_txt:
        lines.append(f"⏳ Duration: {dur_txt}")

    if lines:
        lines.append("")

    if AUTO_DELETE_SECONDS > 0:
        lines.append(
            "⚠️ Note: This video will be auto-deleted from this chat in "
            f"{_human_duration(AUTO_DELETE_SECONDS)}"
        )
        lines.append("")

    lines.append(f"Thanks for using {MAIN_BOT_NAME} ❤️")
    return "\n".join(lines)


def schedule_auto_delete(chat_id, message_id, delay):
    """Delete job DB me queue karo. Sweeper thread ise utha lega —
    process restart / Render sleep ke baad bhi delete hona bacha rahega."""
    if delay <= 0:
        return
    key = f"{chat_id}:{message_id}"
    store.add_deletion(key, {
        "key": key,
        "chat_id": chat_id,
        "message_id": message_id,
        "delete_at": (_now() + datetime.timedelta(seconds=int(delay))).isoformat(),
    })
    print(f"[auto-delete] queued {key} (+{delay}s)")


# ================= TELETHON SIDE (Userbot Relay) =================

_TARGET_BRANDS = ("galaxy", "thestar", "stardeals", "starbot", "star_bots")


def _brand_fix(text):
    """Target bot ke message me uska naam/handle ho to apna laga do."""
    if not text:
        return text

    def _repl(m):
        handle = m.group(0)
        if any(b in handle.lower() for b in _TARGET_BRANDS):
            return SUPPORT_CHANNEL
        return handle

    text = re.sub(r"@[A-Za-z0-9_]{3,}", _repl, text)
    text = re.sub(
        r"(?i)(report us at\s+)@[A-Za-z0-9_]{3,}", r"\1" + SUPPORT_CHANNEL, text
    )
    return text


def _format_status(text):
    """Target bot ka status text — line structure bachao, bar ko code block me.

    (Pehle hum saari newlines collapse kar rahe the, isliye sab ek line me
    chipak jaata tha.)
    """
    if not text:
        return text

    text = re.sub(r"\s*\[\s*\d+\s*/\s*\d+\s*\]\s*", "", text)
    text = text.replace("🔍", "")

    lines = [ln.rstrip() for ln in text.splitlines()]

    cleaned, blank = [], False
    for ln in lines:
        if not ln.strip():
            if not blank:
                cleaned.append("")
            blank = True
        else:
            cleaned.append(ln)
            blank = False

    out = []
    for ln in cleaned:
        is_bar = ("%" in ln) and any(ch in ln for ch in "█▒░▰▱|#")
        if is_bar:
            out.extend(["```", ln.strip(), "```"])
        else:
            out.append(ln)

    return "\n".join(out).strip()


async def _send_start_to_target():
    try:
        await client.send_message(TARGET_BOT, "/start")
        print("[telethon] Target bot ko /start bhej diya gaya hai! ✅")
    except Exception as e:
        print(f"[telethon] /start send fail: {e}")

_STATUS_RE = re.compile(
    r"(progress|\beta\b|uploading|downloading|done:|total:|true size|elapsed|%"
    r"|codec|optimiz|checking video|high-speed|fetching|video formats"
    r"|analyzing|extracting|preparing|converting|please wait)",
    re.IGNORECASE,
)

# Target bot ke error messages — inme se koi bhi mile to download fail maan lo
TARGET_FAIL_PATTERNS = [
    "ek link fir se bhejo",
    "we only support premium and ultra",
    "fanclub link",
    "is not supported",
    "not supported",
    "invalid link",
    "video not found",
    "link is invalid",
    "please report us",
    "no matching formats",
    "payload size restriction",
    "2 gb payload",
    "no formats found",
    "file is too large",
    "too large",
]


async def _safe_send(entity, text):
    """FloodWait aaye to ruk kar dobara bhejo (bahut users ek saath ho to aata hai)."""
    try:
        from telethon.errors import FloodWaitError
    except Exception:
        FloodWaitError = ()

    for attempt in range(3):
        try:
            return await client.send_message(entity, text)
        except FloodWaitError as e:
            wait = min(int(getattr(e, "seconds", 30)) + 2, 90)
            print(f"[telethon] FloodWait {wait}s (attempt {attempt + 1}) — wait kar rahe hain")
            await asyncio.sleep(wait)
        except Exception as e:
            print(f"[telethon] send fail: {e}")
            raise
    return await client.send_message(entity, text)


async def _fetch_from_target(url, user_chat_id, call_msg_id, refund_kind=""):
    """refund_kind: agar download fail ho to credit/free download wapas karne ke liye.

    NOTE: ye ek hi userbot chat me chalta hai, isliye sirf ek download ek waqt pe
    (queue worker se). Yahan min_id se sirf usi link ke BAAD ke messages padhte
    hain, warna doosre user ki video bhi pakdi ja sakti hai.
    """
    # apni baari aayi — status message pe animation wapas chalu karo
    _edit(user_chat_id, call_msg_id, _waiting_text(0))
    start_spinner(user_chat_id, call_msg_id)

    try:
        target_entity = await client.get_entity(TARGET_BOT)
    except Exception as e:
        print(f"[telethon] target entity resolve fail ({e}) — username se bhejenge")
        target_entity = TARGET_BOT

    main_bot_entity = await _main_bot_entity()

    await _safe_send(target_entity, "/start")
    await asyncio.sleep(0.7)

    sent_link = await _safe_send(target_entity, url)
    last_seen_id = sent_link.id
    print(f"[telethon] Link sent to target bot for user {user_chat_id} (msg {last_seen_id})")

    forwarded_video_ids = set()
    saw_progress = False
    ad_clicked = False
    quality_clicked = False
    last_progress_text = ""
    
    # Target bot jitni der kaam kare, hum utni der sunte rahenge.
    # Timeout sirf tab jab wo INACTIVITY_TIMEOUT_SEC tak kuch na bheje.
    started_at = time.time()
    last_activity = time.time()
    seen_texts = {}

    while True:
        await asyncio.sleep(1.5)
        now = time.time()
        if now - started_at > JOB_TIMEOUT_SEC:
            print("[telethon] max job time cross ho gaya")
            break
        if now - last_activity > INACTIVITY_TIMEOUT_SEC:
            print(f"[telethon] {INACTIVITY_TIMEOUT_SEC}s se koi activity nahi")
            break
        # min_id = apne bheje link ka id (hamesha). Isse target bot ki wahi
        # message jo wo baar-baar EDIT karta hai (progress) har baar padhi jaati hai.
        try:
            history = await client.get_messages(
                target_entity, limit=12, min_id=sent_link.id
            )
        except Exception as e:
            print(f"[telethon] get_messages fail: {e}")
            await asyncio.sleep(3)
            continue
        history = list(reversed(history))  # purane pehle

        for msg in history:
            if msg.id > last_seen_id:
                last_seen_id = msg.id
            if msg.text and seen_texts.get(msg.id) != msg.text:
                seen_texts[msg.id] = msg.text
                last_activity = time.time()
            if msg.out: 
                continue 
            
            # ---> CASE A: Target bot ne ERROR de diya <---
            if msg.text:
                _low = msg.text.lower()
                _hit = next((p for p in TARGET_FAIL_PATTERNS if p in _low), None)
                if _hit:
                    print(f"[telethon] Target bot fail ho gaya: '{_hit}'")
                    refund_download(user_chat_id, refund_kind)
                    # target bot ka hi message dikhao — bas uska [1/1] marker hatao
                    _clean = _brand_fix(_format_status(msg.text))
                    _msg = _clean if len(_clean) > 10 else "❌ Download Failed. Kripya doosra link try karein."
                    _edit(user_chat_id, call_msg_id, _msg)
                    return False

            # ---> CASE B: PROGRESS BAR MIRRORING <---
            _low_txt = (msg.text or "").lower()
            _promo_like = any(k in _low_txt for k in (
                "all bots", "increased by", "join @", "subscribe", "t.me/",
                "our channel", "invite", "refer",
            ))
            if (msg.text
                    and not msg.video and not msg.document      # media ka caption status nahi hota
                    and not _promo_like
                    and not (getattr(msg, "forward", None) or getattr(msg, "fwd_from", None))
                    and _STATUS_RE.search(msg.text)):
                progress_text = _brand_fix(_format_status(msg.text))
                if progress_text != last_progress_text:
                    plan_markup = None
                    if not is_premium(user_chat_id):
                        plan_markup = types.InlineKeyboardMarkup()
                        plan_markup.add(types.InlineKeyboardButton("💎 Buy Premium", callback_data="premium_menu"))
                    _edit(
                        user_chat_id,
                        call_msg_id,
                        progress_text,
                        reply_markup=plan_markup,
                    )
                    last_progress_text = progress_text
                    saw_progress = True
                continue # Agar progress bar hai, to aage button check karne ki zarurat nahi

            # ---> CASE C: Video Aagayi <---
            # Kuch target bots seedha video bhej dete hain (koi button/reply nahi),
            # isliye normal video message ko accept karte hain. Chhoti clips
            # (promo) aur non-video documents ignore hote hain.
            _dur = int(getattr(msg.video, "duration", 0) or 0) if msg.video else 0
            _is_video = bool(msg.video) or (
                bool(msg.document)
                and str(getattr(msg.document, "mime_type", "")).startswith("video")
            )
            _elapsed = time.time() - started_at
            # Promo messages target bot kisi CHANNEL se FORWARD karta hai
            # (Star bots wali list, "Only On: @Stardealsxbot" wali video).
            # Asli download kabhi forwarded nahi hota.
            _is_forwarded = bool(
                getattr(msg, "forward", None) or getattr(msg, "fwd_from", None)
            )

            # download-result caption ("Size: ...", "auto-deleted", "Thanks for using")
            _cap = (msg.text or "").lower()
            _cap_is_download = any(k in _cap for k in (
                "size:", "auto-delete", "auto deleted", "thanks for using",
                "downloaded by", "duration:",
            ))

            _is_ours = (
                ad_clicked
                or quality_clicked
                or getattr(msg, "reply_to_msg_id", None) == sent_link.id
                or saw_progress                # target bot ne download progress bheja
                or _cap_is_download            # already-cached video (seedha result)
                or (_dur >= 10 and _elapsed > 90 and not _is_forwarded)
            )

            if _is_forwarded and (msg.video or msg.document):
                print("[telethon] forwarded promo file ignore kiya")
                continue
            if (msg.video or msg.document) and not (_is_video and _is_ours):
                print(
                    f"[telethon] file ignore kiya (video={bool(msg.video)} dur={_dur} "
                    f"reply={getattr(msg, 'reply_to_msg_id', None)} ad={ad_clicked} "
                    f"quality={quality_clicked} progress={saw_progress} cap={_cap_is_download})"
                )
                continue

            if msg.video or msg.document:
                if msg.id not in forwarded_video_ids:
                    print("[telethon] Video aagayi! Forward kar raha hu...")
                    forwarded_video_ids.add(msg.id)
                    
                    forwarded_msg = await client.forward_messages(main_bot_entity, msg)
                    await asyncio.sleep(3) 
                    
                    await client.send_message(
                        main_bot_entity, 
                        f"DELIVER {user_chat_id}",
                        reply_to=forwarded_msg.id
                    )
                    
                    _edit(
                        user_chat_id,
                        call_msg_id,
                        "✅ **Video Uploading Finished!**",
                    )
                    return True

            # ---> CASE D: Menu Buttons Aaye <---
            if msg.buttons:
                menu_type = None
                
                # Check karo ki ye kaunsa menu hai
                for row in msg.buttons:
                    for btn in row:
                        btn_txt = btn.text.lower()
                        if "download" in btn_txt or "telegram" in btn_txt:
                            menu_type = "ad"
                        elif "1080" in btn_txt or "720" in btn_txt or "480" in btn_txt or "auto" in btn_txt:
                            menu_type = "quality"

                # 1. Agar Ad Menu hai aur click nahi hua
                if menu_type == "ad" and not ad_clicked:
                    clicked = False
                    for i, row in enumerate(msg.buttons):
                        for j, btn in enumerate(row):
                            if "download" in btn.text.lower() or "telegram" in btn.text.lower():
                                try:
                                    print(f"[telethon] Clicking Ad Menu: {btn.text}")
                                    await msg.click(i, j) # msg.click(i, j) 100% kaam karta hai
                                    ad_clicked = True
                                    clicked = True
                                except Exception as e:
                                    print(f"Ad click error: {e}")
                                break
                        if clicked: break

                # 2. Agar Quality Menu hai aur click nahi hua
                elif menu_type == "quality" and not quality_clicked:
                    clicked = False
                    for target_quality in ["1080", "720", "480", "240", "auto", "best"]:
                        for i, row in enumerate(msg.buttons):
                            for j, btn in enumerate(row):
                                if target_quality in btn.text.lower():
                                    try:
                                        print(f"[telethon] Clicking Quality: {btn.text}")
                                        await msg.click(i, j)
                                        quality_clicked = True
                                        clicked = True

                                        _edit(
                                            user_chat_id,
                                            call_msg_id,
                                            "⏳ **Video server par connect ho rahi hai...**",
                                        )
                                    except Exception as e:
                                        print(f"Quality click error: {e}")
                                    break
                            if clicked: break
                        if clicked: break
                
    print("[telethon] Error: Video aane me timeout ho gaya.")
    refund_download(user_chat_id, refund_kind)
    _edit(
        user_chat_id,
        call_msg_id,
        "❌ **Timeout Error**\n\nVideo download hone me bohot zyada time lag gaya. Please try again later.\n\n"
        "_(Aapka download credit wapas kar diya gaya hai.)_",
    )
    return False

# ================= DOWNLOAD QUEUE (ek waqt me ek download) =================
# Target bot ke saath ek hi userbot chat hai. Do links ek saath bhejne se
# target bot ka state mix ho jaata tha aur video galat user ko chali jaati thi.
# Isliye ab har download queue me jaati hai aur worker ek-ek karke chalata hai.
job_queue = None
USERBOT_ID = 0
worker_task = None
worker_busy = False        # worker abhi ek job chala raha hai?
active_users = set()       # jinke download chal rahe/queue me hain
MAX_QUEUE = int(os.environ.get('MAX_QUEUE', '15'))


async def _enqueue_job(job):
    """Queue me daalo aur user ko uski position batao."""
    user_id = job["user_chat_id"]
    msg_id = job["call_msg_id"]

    if job_queue is None:
        print("[queue] queue ready nahi hai")
        _edit(user_id, msg_id, "⏳ Bot start ho raha hai — link 10 second baad dobara bhejo.")
        refund_download(user_id, job.get("refund_kind", ""))
        return

    # ek user ka ek hi download ek waqt me
    if user_id in active_users:
        _edit(
            user_id,
            msg_id,
            "⏳ Aapka ek download already chal raha hai.\n\n"
            "Uske khatam hone ke baad naya link bhejo.",
        )
        refund_download(user_id, job.get("refund_kind", ""))
        return

    # queue full — load zyada
    if job_queue.qsize() >= MAX_QUEUE:
        _edit(
            user_id,
            msg_id,
            "🚦 Abhi bahut load hai.\n\nThodi der (2-3 minute) baad link dobara bhejo.",
        )
        refund_download(user_id, job.get("refund_kind", ""))
        return

    pos = job_queue.qsize() + (2 if worker_busy else 1)
    if pos > 1:
        _edit(
            user_id,
            msg_id,
            f"🕒 **Aap queue me hain**\n\nAapse pehle {pos - 1} download baaki hai. "
            "Aapki baari aate hi apne aap shuru ho jaayega — link dobara mat bhejo.",
        )

    active_users.add(user_id)
    await job_queue.put(job)


async def _main_bot_entity():
    """Main bot ki entity — pehle numeric id se (reliable), phir username se."""
    if BOT_ID:
        try:
            return await client.get_entity(BOT_ID)
        except Exception as e:
            print(f"[telethon] entity by id fail: {e}")
    return await client.get_entity(MAIN_BOT_USERNAME)


async def _download_worker():
    global worker_busy
    print("[queue] download worker ready (ek waqt me ek download)")
    while True:
        job = await job_queue.get()
        worker_busy = True
        try:
            await asyncio.wait_for(
                _fetch_from_target(**job), timeout=JOB_TIMEOUT_SEC
            )
        except asyncio.TimeoutError:
            print(f"[queue] job timeout ({JOB_TIMEOUT_SEC}s) — user {job.get('user_chat_id')}")
            refund_download(job["user_chat_id"], job.get("refund_kind", ""))
            _edit(
                job["user_chat_id"],
                job["call_msg_id"],
                "❌ Download start nahi ho paaya (timeout). Link dobara bhejo.",
            )
        except Exception as e:
            print(f"[queue] job fail: {e}")
            try:
                _edit(
                    job["user_chat_id"],
                    job["call_msg_id"],
                    "❌ **Kuch galat ho gaya.** Link dobara bhejo.",
                )
                refund_download(job["user_chat_id"], job.get("refund_kind", ""))
            except Exception:
                pass
        finally:
            worker_busy = False
            active_users.discard(job.get("user_chat_id"))
            job_queue.task_done()


def start_telethon_thread():
    global job_queue, worker_task
    asyncio.set_event_loop(loop)

    while True:
        try:
            loop.run_until_complete(client.connect())
            me = loop.run_until_complete(client.get_me())
            if me is None:
                print("[telethon] SESSION authorized nahi hai — SESSION_STR dobara banao")
                try:
                    bot.send_message(
                        OWNER_ID,
                        "⚠️ Userbot session authorized nahi hai. Naya SESSION_STR banao, "
                        "warna downloads start nahi honge.",
                    )
                except Exception:
                    pass
            else:
                print(f"[telethon] userbot connected: {me.first_name} (id {me.id})")
            break
        except Exception as e:
            print(f"[telethon] connect fail: {e} — 30s me retry")
            time.sleep(30)

    global USERBOT_ID
    try:
        USERBOT_ID = int(getattr(me, "id", 0) or 0)
    except Exception:
        USERBOT_ID = 0

    job_queue = asyncio.Queue()
    worker_task = loop.create_task(_download_worker())
    print("Userbot Session Active...")
    loop.run_forever()

def _restart_userbot():
    """Telethon loop/thread mar gaya ho to naya loop + client bana ke chalu karo."""
    global loop, client, job_queue, worker_task
    print("[watchdog] userbot restart kar rahe hain...")
    try:
        loop = asyncio.new_event_loop()
        client = TelegramClient(StringSession(SESSION_STR), API_ID, API_HASH, loop=loop)
        job_queue = None
        worker_task = None
    except Exception as e:
        print(f"[watchdog] restart setup fail: {e}")
        return
    threading.Thread(target=start_telethon_thread, daemon=True).start()


async def _restart_worker():
    global worker_task
    worker_task = asyncio.ensure_future(_download_worker())


def _userbot_watchdog():
    """Har 45s check: loop chal raha hai, userbot connected hai, worker zinda hai."""
    while True:
        time.sleep(45)
        try:
            if not loop.is_running():
                _restart_userbot()
                continue
            if job_queue is None:
                continue
            if not client.is_connected():
                print("[watchdog] userbot disconnect ho gaya — reconnect")
                asyncio.run_coroutine_threadsafe(client.connect(), loop)
            if worker_task is not None and worker_task.done():
                print("[watchdog] download worker band ho gaya — dobara chalu")
                asyncio.run_coroutine_threadsafe(_restart_worker(), loop)
        except Exception as e:
            print(f"[watchdog] {e}")


threading.Thread(target=start_telethon_thread, daemon=True).start()
threading.Thread(target=_userbot_watchdog, daemon=True).start()
# ====================================================


# ================= PREMIUM STORE + PAYMENT (UPI) =================
try:
    from pymongo import MongoClient
except Exception:
    MongoClient = None


def _now():
    # naive UTC (deprecated utcnow() ki jagah — same behaviour, warning nahi)
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def _ist(dt, fmt="%d %b %Y, %I:%M %p"):
    """naive UTC datetime -> IST string (user ko IST dikhao)."""
    try:
        return dt.replace(tzinfo=datetime.timezone.utc).astimezone(IST).strftime(fmt) + " IST"
    except Exception:
        return str(dt)


class Store:
    """Premium users + orders. MONGODB_URI ho to Mongo, warna local JSON."""

    def __init__(self, mongo_uri, json_path):
        self._lock = threading.Lock()
        self._users = None
        self._orders = None
        self._deletions = None
        self._tokens = None
        self._kv = None
        self._path = json_path
        self._data = {"users": {}, "orders": {}, "deletions": {}, "tokens": {}}

        if mongo_uri and MongoClient:
            try:
                client = MongoClient(mongo_uri, serverSelectionTimeoutMS=8000)
                client.admin.command("ping")
                try:
                    db = client.get_default_database()
                except Exception:
                    db = client["faphouse"]
                self._users = db["users"]
                self._orders = db["orders"]
                self._deletions = db["deletions"]
                self._tokens = db["verify_tokens"]
                self._kv = db["kv"]
                print("[store] MongoDB connected")
                return
            except Exception as e:
                print(f"[store] Mongo connect fail ({e}) — local JSON use hoga")

        self._load()
        print(f"[store] local JSON store: {self._path}")

    def _load(self):
        if os.path.exists(self._path):
            try:
                with open(self._path, "r") as f:
                    self._data = json.load(f)
            except Exception as e:
                print(f"[store] load fail: {e}")

    def _save(self):
        if self._users is not None:
            return
        tmp = self._path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self._data, f)
        os.replace(tmp, self._path)

    def get_user(self, user_id):
        uid = str(user_id)
        if self._users is not None:
            doc = self._users.find_one({"_id": uid}) or {}
            doc.pop("_id", None)
            return doc
        with self._lock:
            return dict(self._data["users"].get(uid, {}))

    def update_user(self, user_id, **fields):
        uid = str(user_id)
        if self._users is not None:
            self._users.update_one({"_id": uid}, {"$set": fields}, upsert=True)
            return
        with self._lock:
            self._data["users"].setdefault(uid, {}).update(fields)
            self._save()

    def save_order(self, order_id, order):
        if self._orders is not None:
            self._orders.update_one({"_id": str(order_id)}, {"$set": order}, upsert=True)
            return
        with self._lock:
            self._data["orders"].setdefault(str(order_id), {}).update(order)
            self._save()

    def get_order(self, order_id):
        if self._orders is not None:
            doc = self._orders.find_one({"_id": str(order_id)}) or {}
            doc.pop("_id", None)
            return doc
        with self._lock:
            return dict(self._data["orders"].get(str(order_id), {}))

    def set_order_status(self, order_id, status):
        self.save_order(order_id, {"status": status})

    # ---- generic key/value (single-instance lock ke liye) ----
    def get_kv(self, key):
        if self._kv is not None:
            doc = self._kv.find_one({"_id": key}) or {}
            doc.pop("_id", None)
            return doc
        with self._lock:
            return dict(self._data.get("kv", {}).get(key, {}))

    def all_user_ids(self):
        """Broadcast ke liye saare user ids."""
        out = []
        if self._users is not None:
            for doc in self._users.find({}, {"_id": 1}):
                try:
                    out.append(int(doc["_id"]))
                except Exception:
                    pass
            return out
        with self._lock:
            for key in self._data.get("users", {}).keys():
                try:
                    out.append(int(key))
                except Exception:
                    pass
        return out

    def stats(self):
        """Admin dashboard ke liye counts."""
        now_iso = _now().isoformat()
        today = _today()

        if self._users is not None:
            total = self._users.count_documents({})
            new_today = self._users.count_documents({"joined": {"$gte": today}})
            verified = self._users.count_documents({"verify_until": {"$gt": now_iso}})
            premium = self._users.count_documents({"premium_until": {"$gt": now_iso}})
            downloads = 0
            try:
                agg = list(self._users.aggregate([
                    {"$group": {"_id": None, "t": {"$sum": "$total_downloads"}}}
                ]))
                if agg and agg[0].get("t"):
                    downloads = int(agg[0]["t"])
            except Exception as e:
                print(f"[stats] agg fail: {e}")
            orders = self._orders.count_documents({}) if self._orders is not None else 0
            return {
                "total": total,
                "new_today": new_today,
                "verified": verified,
                "premium": premium,
                "downloads": downloads,
                "orders": orders,
            }

        with self._lock:
            users = dict(self._data.get("users", {}))
            orders_n = len(self._data.get("orders", {}))

        total = len(users)
        new_today = sum(1 for u in users.values() if str(u.get("joined", "")) >= today)
        verified = sum(
            1 for u in users.values() if str(u.get("verify_until", "")) > now_iso
        )
        premium = sum(
            1 for u in users.values() if str(u.get("premium_until", "")) > now_iso
        )
        downloads = sum(int(u.get("total_downloads", 0) or 0) for u in users.values())
        return {
            "total": total,
            "new_today": new_today,
            "verified": verified,
            "premium": premium,
            "downloads": downloads,
            "orders": orders_n,
        }

    def set_kv(self, key, doc):
        if self._kv is not None:
            self._kv.update_one({"_id": key}, {"$set": doc}, upsert=True)
            return
        with self._lock:
            self._data.setdefault("kv", {})[key] = doc
            self._save()

    # ---- auto-delete queue ----
    def add_deletion(self, key, doc):
        if self._deletions is not None:
            self._deletions.update_one({"_id": key}, {"$set": doc}, upsert=True)
            return
        with self._lock:
            self._data.setdefault("deletions", {})[key] = doc
            self._save()

    def due_deletions(self, now_iso):
        docs = []
        if self._deletions is not None:
            for doc in self._deletions.find({"delete_at": {"$lte": now_iso}}):
                doc.pop("_id", None)
                docs.append(doc)
            return docs
        with self._lock:
            for doc in self._data.get("deletions", {}).values():
                if str(doc.get("delete_at", "")) <= now_iso:
                    docs.append(dict(doc))
        return docs

    def remove_deletion(self, key):
        if self._deletions is not None:
            self._deletions.delete_one({"_id": key})
            return
        with self._lock:
            self._data.setdefault("deletions", {}).pop(key, None)
            self._save()

    # ---- ad verification tokens ----
    def add_token(self, token, doc):
        if self._tokens is not None:
            self._tokens.update_one({"_id": token}, {"$set": doc}, upsert=True)
            return
        with self._lock:
            self._data.setdefault("tokens", {})[token] = doc
            self._save()

    def get_token(self, token):
        if self._tokens is not None:
            doc = self._tokens.find_one({"_id": token}) or {}
            doc.pop("_id", None)
            return doc
        with self._lock:
            return dict(self._data.get("tokens", {}).get(token, {}))

    def update_token(self, token, **fields):
        if self._tokens is not None:
            self._tokens.update_one({"_id": token}, {"$set": fields})
            return
        with self._lock:
            doc = self._data.setdefault("tokens", {}).get(token)
            if doc:
                doc.update(fields)
                self._save()

    def delete_token(self, token):
        if self._tokens is not None:
            self._tokens.delete_one({"_id": token})
            return
        with self._lock:
            self._data.setdefault("tokens", {}).pop(token, None)
            self._save()

    def use_token(self, token):
        if self._tokens is not None:
            self._tokens.update_one({"_id": token}, {"$set": {"used": True, "used_at": _now().isoformat()}})
            return
        with self._lock:
            doc = self._data.setdefault("tokens", {}).get(token)
            if doc:
                doc["used"] = True
                doc["used_at"] = _now().isoformat()
                self._save()


print("[boot] store connect kar raha hai...")
store = Store(MONGODB_URI, DB_PATH)
print("[boot] store ready")
if not SHORTENER_API_KEY:
    print("[boot] ⚠️ SHORTENER_API_KEY set nahi hai — verification links nahi banenge!")


def _deleted_notice_text():
    return (
        "Your video / file has been deleted due to timeout .\n\n"
        "if you want to see it again please resend link.\n\n"
        "आपका वीडियो / फाइल डिलीट कर दी गयी है आपको फिर से देखनी है तो लिंक दोबारा भेजे धन्यवाद!\n\n"
        f"Our Support Channel : {SUPPORT_CHANNEL}"
    )


def send_deleted_notice(chat_id):
    """Delete hone ke baad trash image + caption bhejo (koi button nahi)."""
    caption = _deleted_notice_text()
    try:
        if DELETED_PIC_URL:
            bot.send_photo(chat_id, DELETED_PIC_URL, caption=caption)
        else:
            bot.send_message(chat_id, caption)
    except Exception as e:
        print(f"[auto-delete] notice photo fail: {e}")
        try:
            bot.send_message(chat_id, caption)
        except Exception as e2:
            print(f"[auto-delete] notice fail: {e2}")


def _deletion_sweeper():
    """Har 30 second me due deletions delete karta hai, phir notice bhejta hai."""
    while True:
        try:
            now_iso = _now().isoformat()
            for doc in store.due_deletions(now_iso):
                key = doc.get("key") or f"{doc.get('chat_id')}:{doc.get('message_id')}"
                try:
                    bot.delete_message(doc["chat_id"], doc["message_id"])
                    print(f"[auto-delete] deleted {key}")
                    send_deleted_notice(doc["chat_id"])
                except Exception as e:
                    print(f"[auto-delete] {key} delete fail: {e}")
                store.remove_deletion(key)
        except Exception as e:
            print(f"[auto-delete] sweep error: {e}")
        time.sleep(30)


threading.Thread(target=_deletion_sweeper, daemon=True).start()
awaiting_utr = {}


def premium_until(user_id):
    """Active premium expiry (datetime) ya None."""
    exp = store.get_user(user_id).get("premium_until")
    if not exp:
        return None
    try:
        until = datetime.datetime.fromisoformat(str(exp))
    except Exception:
        return None
    return until if until > _now() else None


def is_premium(user_id):
    return premium_until(user_id) is not None


def grant_premium(user_id, days):
    base = premium_until(user_id) or _now()
    until = base + datetime.timedelta(days=int(days))
    store.update_user(user_id, premium_until=until.isoformat())
    return until


def revoke_premium(user_id):
    store.update_user(user_id, premium_until=None)


def _today():
    return _now().strftime("%Y-%m-%d")


def usage_today(user_id):
    user = store.get_user(user_id)
    if user.get("usage_date") != _today():
        return 0
    return int(user.get("usage_count", 0))


def bump_usage(user_id):
    user = store.get_user(user_id)
    store.update_user(
        user_id,
        usage_date=_today(),
        usage_count=usage_today(user_id) + 1,
        total_downloads=int(user.get("total_downloads", 0)) + 1,
    )


def refund_download(user_id, kind):
    """Download fail ho gaya to jo consume hua tha wo wapas karo."""
    if kind not in ("free", "credits"):
        return

    user = store.get_user(user_id)
    fields = {}

    if kind == "free":
        fields["free_used"] = max(0, int(user.get("free_used", 0)) - 1)
    elif kind == "credits":
        fields["credits"] = int(user.get("credits", 0)) + 1

    # stats bhi wapas
    fields["usage_count"] = max(0, int(user.get("usage_count", 0)) - 1)
    fields["total_downloads"] = max(0, int(user.get("total_downloads", 0)) - 1)

    store.update_user(user_id, **fields)
    print(f"[refund] {user_id} ka {kind} download wapas kiya")


def verify_active_until(user_id):
    """Ads verify karne ke baad ka unlimited time (datetime) ya None."""
    exp = store.get_user(user_id).get("verify_until")
    if not exp:
        return None
    try:
        until = datetime.datetime.fromisoformat(str(exp))
    except Exception:
        return None
    return until if until > _now() else None


def grant_verify_time(user_id, minutes=None):
    minutes = int(minutes or ADS_REWARD_MINUTES)
    until = _now() + datetime.timedelta(minutes=minutes)
    store.update_user(user_id, verify_until=until.isoformat())
    return until


def consume_download(user_id):
    """Ek download consume karo. Returns (allowed, info).
    info: 'premium' | 'verified' | 'credits' | 'free' | 'verify' | 'daily'
    """
    if is_premium(user_id):
        bump_usage(user_id)
        return True, "premium"

    if verify_active_until(user_id):
        bump_usage(user_id)
        return True, "verified"

    if FREE_DAILY_LIMIT > 0 and usage_today(user_id) >= FREE_DAILY_LIMIT:
        return False, "daily"

    user = store.get_user(user_id)
    credits = int(user.get("credits", 0))
    if credits > 0:
        store.update_user(user_id, credits=credits - 1)
        bump_usage(user_id)
        return True, "credits"

    free_used = int(user.get("free_used", 0))
    if free_used < FREE_TRIAL_DOWNLOADS:
        store.update_user(user_id, free_used=free_used + 1)
        bump_usage(user_id)
        return True, "free"

    return False, "verify"


def downloads_left_text(user_id):
    if is_premium(user_id):
        return "Unlimited (Premium)"

    until = verify_active_until(user_id)
    if until:
        mins = max(1, int((until - _now()).total_seconds() // 60))
        return f"Unlimited — verified ({mins} min left)"

    user = store.get_user(user_id)
    credits = int(user.get("credits", 0))
    free_used = int(user.get("free_used", 0))
    free_left = max(0, FREE_TRIAL_DOWNLOADS - free_used)
    if credits > 0:
        return f"{credits} (ad-verified) + {free_left} free"
    return f"{free_left} free"


# ---------- Ads verification (shortlink) ----------
def make_short_link(dest_url, alias=None):
    """Shortener se chhota link banao (Shortxlinks). Fail ho to None."""
    if not SHORTENER_API_KEY:
        print("[ads] SHORTENER_API_KEY set nahi hai — seedha link use hoga")
        return None

    params = {"api": SHORTENER_API_KEY, "url": dest_url}
    if alias:
        params["alias"] = alias

    for attempt in range(1, 4):
        try:
            r = requests.get(SHORTENER_ENDPOINT, params=params, timeout=20)
            r.raise_for_status()
            text = (r.text or "").strip().strip('"').strip("'")
            if text.startswith("http"):
                return text
            try:
                data = r.json()
            except Exception:
                data = {}
            for key in ("shortenedUrl", "shortened_url", "shorturl", "short_url", "url", "link"):
                val = data.get(key)
                if isinstance(val, str) and val.startswith("http"):
                    return val
            print(f"[ads] shortener response samajh nahi aaya (try {attempt}): {text[:200]}")
        except Exception as e:
            print(f"[ads] shortener fail (try {attempt}): {e}")
        time.sleep(2)
    return None


def create_verify_link(user_id):
    """Ad verification link banao.

    Anti-bypass: PUBLIC_URL set hai to bot apna gateway link deta hai
    (https://<app>/r/<token>) — shortener link user ko dikhta hi nahi, isliye
    wo kisi bypass bot ko de nahi sakta. Gateway page pehle checks chalata hai,
    phir ad pe bhejta hai, aur tabhi token 'gateway_passed' hota hai.
    Fail hone par None return — bypass kabhi nahi milta (fail closed).
    """
    token = "".join(random.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=20))
    bot_username = MAIN_BOT_USERNAME.lstrip("@")
    deep_link = f"https://t.me/{bot_username}?start=verify_{token}"
    require_gateway = bool(PUBLIC_URL)

    store.add_token(token, {
        "token": token,
        "user_id": int(user_id),
        "created": _now().isoformat(),
        "created_ts": int(time.time()),
        "used": False,
        "link_used": False,
        "gateway_passed": False,
        "require_gateway": require_gateway,
    })

    if require_gateway:
        gateway_url = f"{PUBLIC_URL}/r/{token}"
        if VERIFY_LINK_MODE == "page_first":
            ad_link = make_short_link(deep_link)
            # Ad link nahi bana (ya wo seedha t.me link hai) to verification
            # BLOCK karo — warna button dabate hi verify ho jaayega (bypass).
            if not ad_link or "t.me/" in ad_link:
                store.delete_token(token)
                print("[ads] ad link nahi bana — verification blocked (fail closed)")
                return None, token
            store.update_token(token, ad_link=ad_link)
        print(f"[ads] gateway link for {user_id}: {gateway_url} ({VERIFY_LINK_MODE})")
        return gateway_url, token

    print("[ads] PUBLIC_URL set nahi hai — gateway off (bypass possible)")
    short = make_short_link(deep_link)
    return (short or deep_link), token


def handle_verify_payload(message, token):
    """Ads dekhne ke baad user /start verify_<token> se aata hai."""
    chat_id = message.chat.id
    user_id = message.from_user.id
    doc = store.get_token(token)

    if not doc:
        bot.send_message(
            chat_id,
            "❌ Ye verification link valid nahi hai. /verify se naya link banao.",
        )
        return

    if doc.get("used"):
        bot.send_message(
            chat_id, "❌ Ye link pehle use ho chuka hai. /verify se naya link banao."
        )
        return

    if int(doc.get("user_id", 0)) != user_id:
        bot.send_message(
            chat_id, "❌ Ye link kisi aur user ka hai. /verify se apna link banao."
        )
        return

    if doc.get("require_gateway") and not doc.get("gateway_passed"):
        bot.send_message(
            chat_id,
            "❌ Ye link gateway se verify nahi hua.\n\n"
            "Bot ke 'Verify Now' button se naya link lo aur use hi kholo.",
        )
        return

    created_ts = int(doc.get("created_ts", 0) or 0)
    if created_ts and (time.time() - created_ts) > VERIFY_TOKEN_TTL_MIN * 60:
        bot.send_message(
            chat_id, "⌛ Ye link expire ho gaya. /verify se naya link banao."
        )
        return

    store.use_token(token)
    until = grant_verify_time(user_id)

    bot.send_message(
        chat_id,
        "✅ **Verification complete!**\n\n"
        f"🎁 Agle **{ADS_REWARD_MINUTES} minute tak UNLIMITED downloads**.\n"
        f"⏳ Valid till: {_ist(until, '%I:%M %p')}\n\n"
        "Ab jitni videos chahiye bhejo! 🚀",
        reply_markup=get_main_keyboard(user_id),
        parse_mode="Markdown",
    )


@bot.message_handler(commands=['verify'])
def verify_command(message):
    user_id = message.from_user.id
    if not force_join_gate(message.chat.id, user_id):
        return
    if is_premium(user_id):
        bot.send_message(
            message.chat.id, "💎 Aap Premium user ho — unlimited downloads, koi ads nahi!"
        )
        return
    link, _ = create_verify_link(user_id)
    if not link:
        bot.send_message(
            message.chat.id,
            "⚠️ **Verification abhi available nahi hai.** Thodi der baad try karo.",
            parse_mode="Markdown",
        )
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("🔓 Verify Now (Ads)", url=link))
    markup.add(types.InlineKeyboardButton("📺 How To Verify", url=TUT_VID))
    bot.send_message(
        message.chat.id,
        f"🔓 **Ad Verification**\n\n"
        f"Link kholo, checks complete karo, phir {ADS_REWARD_MINUTES} minute ke liye unlimited downloads milenge.\n"
        "Samajh nahi aa raha? 'How To Verify' dabao.",
        reply_markup=markup,
        parse_mode="Markdown",
    )


def upi_qr(amount, note):
    """UPI intent ka QR (PNG BytesIO) — amount pre-filled."""
    import qrcode

    upi_url = (
        f"upi://pay?pa={quote(UPI_ID)}&pn={quote(UPI_NAME)}"
        f"&am={amount}&cu=INR&tn={quote(note)}"
    )
    qr = qrcode.QRCode(box_size=10, border=3)
    qr.add_data(upi_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


# ---------- Razorpay helpers (auto verification) ----------
def _rzp_auth():
    return (RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)


def rzp_create_order(receipt, amount_paise, notes):
    r = requests.post(
        f"{RAZORPAY_API}/orders",
        auth=_rzp_auth(),
        json={
            "amount": int(amount_paise),
            "currency": "INR",
            "receipt": str(receipt),
            "notes": notes,
        },
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def rzp_create_qr(receipt, amount_paise, description, notes):
    r = requests.post(
        f"{RAZORPAY_API}/payments/qr_codes",
        auth=_rzp_auth(),
        json={
            "type": "upi_qr",
            "name": UPI_NAME,
            "usage": "single_use",
            "fixed_amount": True,
            "payment_amount": int(amount_paise),
            "description": description,
            "notes": notes,
            "close_by": int(time.time()) + 3600,
        },
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def rzp_order_status(rzp_order_id):
    r = requests.get(
        f"{RAZORPAY_API}/orders/{rzp_order_id}", auth=_rzp_auth(), timeout=20
    )
    r.raise_for_status()
    return r.json()


def rzp_qr_payments(qr_id):
    r = requests.get(
        f"{RAZORPAY_API}/payments/qr_codes/{qr_id}/payments",
        auth=_rzp_auth(),
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def _rzp_order_paid(order):
    """Gateway se poochho ki paisa aaya ya nahi."""
    if not AUTO_VERIFY:
        return False

    rzp_id = order.get("rzp_order_id")
    if rzp_id:
        try:
            if rzp_order_status(rzp_id).get("status") == "paid":
                return True
        except Exception as e:
            print(f"[rzp] order status fail: {e}")

    qr_id = order.get("qr_id")
    if qr_id:
        try:
            items = (rzp_qr_payments(qr_id) or {}).get("items") or []
            if items:
                return True
        except Exception as e:
            print(f"[rzp] qr payments fail: {e}")

    return False


def activate_order(order_id, source="auto"):
    """Payment confirm — premium activate + user ko batao. Idempotent."""
    order = store.get_order(order_id)
    if not order:
        print(f"[premium] activate: order {order_id} nahi mila")
        return False
    if order.get("status") == "approved":
        return False
    if order.get("status") == "cancelled":
        print(f"[premium] activate: order {order_id} cancelled tha, skip")
        return False

    user_id = order.get("user_id")
    until = grant_premium(user_id, int(order.get("days", 0)))
    store.save_order(order_id, {
        "status": "approved",
        "approved_at": _now().isoformat(),
        "source": source,
    })
    print(f"[premium] order {order_id} approved via {source} -> user {user_id}")

    try:
        bot.send_message(
            user_id,
            "✅ **Payment detected!**\n\n"
            f"💎 Premium: {_expiry_text(until, order.get('days', 0))}\n"
            f"🧾 Order: {order_id}\n\n"
            "Ab unlimited downloads — enjoy! 🚀",
            parse_mode="Markdown",
        )
    except Exception as e:
        print(f"[premium] user notify fail: {e}")
    return True


def watch_payment(order_id):
    """Background me payment check karta rehta hai (webhook na aaye to bhi)."""
    def run():
        rounds = max(1, (PAYMENT_WATCH_MINUTES * 60) // 20)
        for _ in range(rounds):
            time.sleep(20)
            order = store.get_order(order_id)
            if not order or order.get("status") in ("approved", "cancelled"):
                return
            if _rzp_order_paid(order):
                activate_order(order_id, source="poll")
                return
        print(f"[rzp] order {order_id} watch timeout")

    threading.Thread(target=run, daemon=True).start()


def _verify_webhook(body, signature):
    if not RAZORPAY_WEBHOOK_SECRET:
        print("[webhook] RAZORPAY_WEBHOOK_SECRET set nahi hai — request reject")
        return False
    expected = hmac.new(
        RAZORPAY_WEBHOOK_SECRET.encode(), body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def _handle_rzp_event(payload):
    event = payload.get("event", "")
    if event not in ("payment.captured", "order.paid", "qr_code.credited"):
        print(f"[webhook] ignore event: {event}")
        return

    entities = payload.get("payload") or {}
    notes = {}
    for key in ("payment", "order", "qr_code"):
        entity = ((entities.get(key) or {}).get("entity") or {})
        if entity.get("notes"):
            notes = entity["notes"]
            break

    order_id = str(notes.get("order_id") or "")
    if not order_id:
        print("[webhook] notes me order_id nahi mila")
        return

    print(f"[webhook] {event} -> order {order_id}")
    activate_order(order_id, source=f"webhook:{event}")


def plans_markup():
    """Sirf plan buttons — payment ka screen plan chunne ke baad aata hai."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    for key, plan in PLANS.items():
        markup.add(types.InlineKeyboardButton(plan["label"], callback_data=f"plan:{key}"))
    markup.add(types.InlineKeyboardButton("⬅️ Back to Home", callback_data="back_home"))
    return markup


def premium_text():
    return (
        "💎 **Premium Plans**\n\n"
        "♾ Unlimited downloads • 🚫 No ads • ⚡ Instant\n\n"
        "Neeche se apna plan chuno 👇"
    )


def send_plans(chat_id):
    sent_photo = False
    if PREMIUM_BANNER_URL:
        try:
            bot.send_photo(
                chat_id,
                PREMIUM_BANNER_URL,
                caption=premium_text(),
                reply_markup=plans_markup(),
                parse_mode="Markdown",
            )
            sent_photo = True
        except Exception as e:
            print(f"[premium] banner fail: {e}")
    if not sent_photo:
        bot.send_message(
            chat_id,
            premium_text(),
            reply_markup=plans_markup(),
            parse_mode="Markdown",
        )


@bot.message_handler(commands=['premium', 'plans', 'buy'])
def premium_command(message):
    if not force_join_gate(message.chat.id, message.from_user.id):
        return
    if is_premium(message.from_user.id):
        bot.send_message(
            message.chat.id,
            f"💎 Aap already Premium ho!\n\n{_plan_line(premium_until(message.from_user.id))}",
        )
        return
    send_plans(message.chat.id)


@bot.message_handler(func=lambda msg: msg.text == "💎 Premium")
def premium_button(message):
    if not force_join_gate(message.chat.id, message.from_user.id):
        return
    if is_premium(message.from_user.id):
        bot.send_message(
            message.chat.id,
            f"💎 Aap already Premium ho!\n\n{_plan_line(premium_until(message.from_user.id))}",
        )
        return
    send_plans(message.chat.id)


@bot.message_handler(commands=['cancel'])
def cancel_command(message):
    user_requests.pop(message.chat.id, None)
    awaiting_utr.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "✅ Sab reset ho gaya. Naya link bhej do.")


@bot.callback_query_handler(func=lambda call: call.data == "premium_menu")
def cb_premium_menu(call):
    bot.answer_callback_query(call.id)
    if not force_join_gate(call.message.chat.id, call.from_user.id):
        return
    send_plans(call.message.chat.id)


@bot.callback_query_handler(func=lambda call: call.data == "premium_cancel")
def cb_premium_cancel(call):
    awaiting_utr.pop(call.from_user.id, None)
    bot.answer_callback_query(call.id, "Cancel ho gaya.")
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass


@bot.callback_query_handler(func=lambda call: call.data.startswith("plan:"))
def cb_plan(call):
    key = call.data.split(":", 1)[1]
    plan = PLANS.get(key)
    if not plan:
        bot.answer_callback_query(call.id, "Plan nahi mila, /premium dobara bhejo.", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    start_payment(call.message.chat.id, call.from_user.id, key)


@bot.callback_query_handler(func=lambda call: call.data == "back_home")
def cb_back_home(call):
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        "🏠 **Home**\n\n"
        "📥 Apna Faphouse link bhejo, baaki mera kaam!\n"
        "💎 Premium ke liye /premium bhejo.",
        reply_markup=get_main_keyboard(call.from_user.id),
        parse_mode="Markdown",
    )


def start_payment(chat_id, user_id, key):
    """Order banao aur payment screen bhejo (auto gateway ya manual UPI)."""
    plan = PLANS.get(key)
    if not plan:
        bot.send_message(chat_id, "Plan nahi mila. /premium dobara bhejo.")
        return

    order_id = str(random.randint(10000000, 99999999))
    store.save_order(order_id, {
        "user_id": user_id,
        "plan": key,
        "price": plan["price"],
        "days": plan["days"],
        "status": "pending",
        "created": _now().isoformat(),
    })

    notes = {
        "order_id": order_id,
        "user_id": str(user_id),
        "days": str(plan["days"]),
    }

    # ---- Auto mode: gateway QR banao, payment khud detect hoga ----
    if AUTO_VERIFY:
        try:
            rzp_order = rzp_create_order(order_id, plan["price"] * 100, notes)
            qr = rzp_create_qr(
                order_id, plan["price"] * 100, f"Premium {order_id}", notes
            )
            store.save_order(order_id, {
                "rzp_order_id": rzp_order.get("id"),
                "qr_id": qr.get("id"),
                "qr_image": qr.get("image_url"),
            })

            caption = (
                "💎 **Premium Subscription Payment**\n\n"
                f"💰 Amount: ₹{plan['price']}\n"
                f"📅 Validity: {_validity_text(plan['days'])}\n"
                f"🧾 Order ID: {order_id}\n\n"
                "**Payment Instructions:**\n"
                "1️⃣ Neeche wala QR kisi bhi UPI app se scan karo\n"
                f"2️⃣ Exactly ₹{plan['price']} pay karo\n"
                "3️⃣ Payment **automatically detect** ho jaayegi\n\n"
                "⚡ Premium khud activate ho jaayega — screenshot bhejne ki zarurat nahi."
            )
            markup = types.InlineKeyboardMarkup(row_width=1)
            markup.add(types.InlineKeyboardButton(
                "🔄 Check Payment", callback_data=f"checkpay:{order_id}"))
            markup.add(types.InlineKeyboardButton(
                "❌ CANCEL ORDER", callback_data=f"cancelorder:{order_id}"))

            image = qr.get("image_url")
            if image:
                bot.send_photo(
                    chat_id, image,
                    caption=caption, reply_markup=markup, parse_mode="Markdown",
                )
            else:
                bot.send_photo(
                    chat_id,
                    upi_qr(plan["price"], f"Premium {order_id}"),
                    caption=caption, reply_markup=markup, parse_mode="Markdown",
                )

            watch_payment(order_id)
            return
        except Exception as e:
            print(f"[rzp] auto order fail: {e} — manual flow pe fallback")

    # ---- Manual fallback (gateway keys nahi hain ya API fail hui) ----
    caption = (
        "💎 **Premium Subscription Payment**\n\n"
        f"💰 Amount: ₹{plan['price']}\n"
        f"📅 Validity: {_validity_text(plan['days'])}\n"
        f"🧾 Order ID: {order_id}\n"
        f"🏦 UPI ID: {UPI_ID}\n\n"
        "**Payment Instructions:**\n"
        "1️⃣ Neeche wala QR kisi bhi UPI app se scan karo\n"
        f"2️⃣ Exactly ₹{plan['price']} pay karo\n"
        "3️⃣ Payment ke baad 'Send Payment Proof' dabao\n\n"
        f"⚠️ Sirf exact ₹{plan['price']} pay karo — kam amount par order verify nahi hoga.\n"
        "⚠️ Proof verify hone ke baad premium activate ho jaayega."
    )
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(
        "📲 Scan to Pay", callback_data=f"scanqr:{order_id}"))
    markup.add(types.InlineKeyboardButton(
        "📤 Send Payment Proof", callback_data=f"paid:{order_id}"))
    markup.add(types.InlineKeyboardButton(
        "❌ CANCEL ORDER", callback_data=f"cancelorder:{order_id}"))

    try:
        bot.send_photo(
            chat_id,
            upi_qr(plan["price"], f"Premium {order_id}"),
            caption=caption,
            reply_markup=markup,
            parse_mode="Markdown",
        )
    except Exception as e:
        print(f"[premium] QR send fail: {e}")
        bot.send_message(
            chat_id,
            caption + f"\n\nUPI ID: {UPI_ID}",
            reply_markup=markup,
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("pay:"))
def cb_pay(call):
    bot.answer_callback_query(call.id, "QR ban raha hai...")
    start_payment(call.message.chat.id, call.from_user.id, call.data.split(":", 1)[1])


@bot.callback_query_handler(func=lambda call: call.data == "scanqr")
def cb_scan_qr_plain(call):
    bot.answer_callback_query(call.id)
    try:
        bot.send_photo(
            call.message.chat.id,
            SCAN_QR_URL,
            caption=(
                "📲 **Scan to Pay**\n\n"
                f"🏦 UPI ID: {UPI_ID}\n"
                "Kisi bhi UPI app se QR scan karo.\n"
                "Payment ke baad 'Send Payment Proof' bhejo."
            ),
            parse_mode="Markdown",
        )
    except Exception as e:
        print(f"[premium] scan qr fail: {e}")
        bot.send_message(call.message.chat.id, f"🏦 UPI ID: {UPI_ID}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("scanqr:"))
def cb_scan_qr_order(call):
    order_id = call.data.split(":", 1)[1]
    order = store.get_order(order_id)
    bot.answer_callback_query(call.id)

    if order:
        caption = (
            "📲 **Scan to Pay**\n\n"
            f"💰 Amount: ₹{order.get('price')}\n"
            f"📅 Validity: {_validity_text(order.get('days', 0))}\n"
            f"🧾 Order ID: {order_id}\n"
            f"🏦 UPI ID: {UPI_ID}\n\n"
            "Payment ke baad 'Send Payment Proof' bhejo."
        )
    else:
        caption = f"📲 **Scan to Pay**\n\n🏦 UPI ID: {UPI_ID}"

    try:
        bot.send_photo(
            call.message.chat.id, SCAN_QR_URL, caption=caption, parse_mode="Markdown"
        )
    except Exception as e:
        print(f"[premium] scan qr fail: {e}")
        bot.send_message(call.message.chat.id, caption, parse_mode="Markdown")


@bot.callback_query_handler(func=lambda call: call.data.startswith("checkpay:"))
def cb_checkpay(call):
    order_id = call.data.split(":", 1)[1]
    order = store.get_order(order_id)
    if not order:
        bot.answer_callback_query(call.id, "Order nahi mila.", show_alert=True)
        return
    if order.get("status") == "approved":
        bot.answer_callback_query(call.id, "✅ Payment already verified!", show_alert=True)
        return
    if _rzp_order_paid(order):
        activate_order(order_id, source="manual-check")
        bot.answer_callback_query(call.id, "✅ Payment mil gaya! Premium active.", show_alert=True)
    else:
        bot.answer_callback_query(
            call.id, "Abhi payment nahi mili. 30 second baad try karo.", show_alert=True
        )


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancelorder:"))
def cb_cancel_order(call):
    order_id = call.data.split(":", 1)[1]
    store.set_order_status(order_id, "cancelled")
    bot.answer_callback_query(call.id, "Order cancel ho gaya.")
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception:
        pass
    awaiting_utr.pop(call.from_user.id, None)
    bot.send_message(
        call.message.chat.id,
        "❌ Payment process cancelled. Naya order start karne ke liye /premium bhejo.",
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("paid:"))
def cb_paid(call):
    order_id = call.data.split(":", 1)[1]
    order = store.get_order(order_id)
    if not order or order.get("status") in ("cancelled", "approved"):
        bot.answer_callback_query(
            call.id, "Ye order valid nahi hai. /premium se naya order banao.", show_alert=True
        )
        return
    awaiting_utr[call.from_user.id] = (order_id, time.time())
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        "🧾 APNA **UTR / TRANSACTION ID** (12 DIGIT) BHEJO,\n"
        "YA PAYMENT KA SCREENSHOT BHEJO.\n\n"
        f"ORDER ID: {order_id}",
        parse_mode="Markdown",
    )


def _looks_like_proof(message):
    """Sirf real proof (photo ya UTR jaisa text) accept karo —
    buttons/commands ko UTR mat samajho."""
    if getattr(message, "photo", None):
        return True
    text = (message.text or "").strip()
    if not text or text.startswith("/"):
        return False
    if text in ("📥 Download", "📊 Status", "💎 Premium"):
        return False
    return bool(re.fullmatch(r"[A-Za-z0-9]{8,22}", text))


@bot.message_handler(
    content_types=['photo', 'text'],
    func=lambda m: m.from_user.id in awaiting_utr and _looks_like_proof(m),
)
def handle_utr(message):
    saved = awaiting_utr.pop(message.from_user.id, None)
    if not saved:
        return
    order_id, started_at = saved
    if time.time() - started_at > 15 * 60:
        bot.send_message(
            message.chat.id,
            "⌛ Proof bhejne ka time nikal gaya. 'Send Payment Proof' dobara dabao.",
        )
        return
    order = store.get_order(order_id)
    if not order:
        bot.send_message(message.chat.id, "Order nahi mila. /premium se naya order banao.")
        return

    utr = (message.text or "").strip() or "(screenshot)"
    store.save_order(order_id, {
        "utr": utr,
        "status": "claimed",
        "claimed_at": _now().isoformat(),
    })

    bot.send_message(
        message.chat.id,
        "✅ Payment claim mil gaya!\n\n"
        "Verify hone me 5-10 minute lag sakte hain. Approve hote hi premium activate ho jaayega.",
    )

    owner_text = (
        "🔔 NEW PAYMENT CLAIM\n\n"
        f"User: {getattr(message.from_user, 'first_name', '')} (id: {message.from_user.id})\n"
        f"Order: {order_id}\n"
        f"Amount: Rs {order.get('price')}\n"
        f"Days: {order.get('days')}\n"
        f"UTR / Note: {utr}"
    )
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ Approve", callback_data=f"approve:{order_id}"),
        types.InlineKeyboardButton("❌ Reject", callback_data=f"reject:{order_id}"),
    )

    try:
        if message.photo:
            bot.send_photo(
                OWNER_ID, message.photo[-1].file_id,
                caption=owner_text, reply_markup=markup,
            )
        else:
            bot.send_message(OWNER_ID, owner_text, reply_markup=markup)
    except Exception as e:
        print(f"[premium] owner notify fail: {e}")


@bot.callback_query_handler(func=lambda call: call.data.startswith(("approve:", "reject:")))
def cb_verify(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "Sirf owner ye kar sakta hai.", show_alert=True)
        return

    action, order_id = call.data.split(":", 1)
    order = store.get_order(order_id)
    if not order:
        bot.answer_callback_query(call.id, "Order nahi mila.", show_alert=True)
        return

    user_id = order.get("user_id")
    if action == "approve":
        until = grant_premium(user_id, order.get("days", 0))
        store.set_order_status(order_id, "approved")
        bot.answer_callback_query(call.id, "Approved ✅")
        try:
            bot.send_message(
                user_id,
                "✅ **Payment mil gaya!**\n\n"
                f"💎 Premium: {_expiry_text(until, order.get('days', 0))}\n\n"
                "Ab unlimited downloads — enjoy! 🚀",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard(user_id),
            )
        except Exception as e:
            print(f"[premium] user notify fail: {e}")
    else:
        store.set_order_status(order_id, "rejected")
        bot.answer_callback_query(call.id, "Rejected ❌")
        try:
            bot.send_message(
                user_id,
                "❌ Payment verify nahi hua.\n\n"
                f"Agar paisa cut gaya hai to support pe message karo: {HELP_LINK}\n"
                f"Order ID: {order_id}",
            )
        except Exception as e:
            print(f"[premium] user notify fail: {e}")

    label = "✅ APPROVED" if action == "approve" else "❌ REJECTED"
    try:
        if call.message.caption is not None:
            bot.edit_message_caption(
                caption=call.message.caption + "\n\n" + label,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
            )
        else:
            bot.edit_message_text(
                text=(call.message.text or "") + "\n\n" + label,
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
            )
    except Exception:
        pass


@bot.message_handler(commands=['grant'])
def cmd_grant(message):
    """/grant <user_id> <days>"""
    if message.from_user.id != OWNER_ID:
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        bot.send_message(message.chat.id, "Use: /grant <user_id> <days>")
        return
    try:
        user_id = int(parts[1])
        days = int(parts[2])
    except ValueError:
        bot.send_message(message.chat.id, "user_id aur days number hone chahiye.")
        return
    until = grant_premium(user_id, days)
    bot.send_message(
        message.chat.id,
        f"✅ {user_id} ko {days} din ka premium diya. Expiry: {_ist(until)}",
    )
    try:
        bot.send_message(
            user_id,
            f"💎 Premium activated! Valid till {_ist(until)}.",
        )
    except Exception:
        pass


@bot.message_handler(commands=['revoke'])
def cmd_revoke(message):
    """/revoke <user_id>"""
    if message.from_user.id != OWNER_ID:
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        bot.send_message(message.chat.id, "Use: /revoke <user_id>")
        return
    try:
        user_id = int(parts[1])
    except ValueError:
        bot.send_message(message.chat.id, "user_id number hona chahiye.")
        return
    revoke_premium(user_id)
    bot.send_message(message.chat.id, f"✅ {user_id} ka premium hata diya.")


# ================= BOT UI =================
# ================= FORCE JOIN =================
_member_cache = {}


def is_channel_member(user_id, force=False):
    """Channel member hai ya nahi (10 min cache)."""
    if not FORCE_JOIN:
        return True
    now = time.time()
    if not force:
        cached = _member_cache.get(user_id)
        if cached and now - cached[1] < 600:
            return cached[0]

    try:
        member = bot.get_chat_member(FORCE_JOIN_CHANNEL, user_id)
        status = str(getattr(member, "status", "")).lower()
        ok = any(k in status for k in ("member", "administrator", "creator", "owner"))
        if "left" in status or "kicked" in status or "restricted" in status:
            ok = False
    except Exception as e:
        # bot admin nahi hai / channel galat hai to bot ko block na karo
        print(f"[join] check fail ({e}) — is user ko allow kar rahe hain")
        ok = True

    _member_cache[user_id] = (ok, now)
    return ok


def _join_caption(name=""):
    return (
        "<blockquote>JOIN OUR CHANNEL AND THEN CLICK ON "
        "TRY AGAIN TO GET YOUR VIDEO.</blockquote>"
    )


def send_join_prompt(chat_id, name=""):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(
        f"📢 {FORCE_JOIN_TITLE} ↗", url=FORCE_JOIN_URL))
    markup.add(types.InlineKeyboardButton("♻️ TRY AGAIN", callback_data="checkjoin"))

    caption = _join_caption(name or "boss")
    try:
        if WELCOME_IMG_URL:
            bot.send_photo(chat_id, WELCOME_IMG_URL, caption=caption,
                           reply_markup=markup, parse_mode="HTML")
            return
    except Exception as e:
        print(f"[join] photo fail: {e}")
    bot.send_message(chat_id, caption, reply_markup=markup, parse_mode="HTML")


def force_join_gate(chat_id, user_id, name=""):
    """True = aage badhne do, False = join prompt bhej diya."""
    if is_channel_member(user_id):
        return True
    send_join_prompt(chat_id, name)
    return False


@bot.callback_query_handler(func=lambda call: call.data == "checkjoin")
def cb_checkjoin(call):
    name = getattr(call.from_user, "first_name", "") or "boss"
    if is_channel_member(call.from_user.id, force=True):
        bot.answer_callback_query(call.id, "✅ Verified!")
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        send_welcome(call.message.chat.id, name)
    else:
        bot.answer_callback_query(
            call.id, "Abhi channel join nahi kiya hai. Join karke phir TRY AGAIN dabao.",
            show_alert=True,
        )


def get_main_keyboard(user_id=None):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [
        types.KeyboardButton("📥 Download"),
        types.KeyboardButton("📊 Status"),
    ]
    if user_id is None or not is_premium(user_id):
        buttons.append(types.KeyboardButton("💎 Premium"))
    markup.add(*buttons)
    return markup

def register_user(message):
    """Naya user DB me record karo (joined date ke saath) — stats ke liye."""
    try:
        user_id = message.from_user.id
        existing = store.get_user(user_id)
        if existing.get("joined"):
            return
        store.update_user(
            user_id,
            joined=_now().isoformat(),
            first_name=(message.from_user.first_name or "")[:64],
            username=(message.from_user.username or "")[:64],
        )
        print(f"[users] new user {user_id} ({message.from_user.first_name})")
    except Exception as e:
        print(f"[users] register fail: {e}")


@bot.message_handler(commands=['health'])
def cmd_health(message):
    if message.from_user.id != OWNER_ID:
        return
    q = job_queue.qsize() if job_queue is not None else -1
    try:
        connected = client.is_connected()
    except Exception:
        connected = "?"

    src = "env se" if os.environ.get('TARGET_BOT') else "DEFAULT — env me TARGET_BOT set karo"
    same_bot = TARGET_BOT.lstrip("@").lower() == MAIN_BOT_USERNAME.lstrip("@").lower()

    lines = [
        "🩺 Bot Health",
        "",
        f"Userbot: {'connected' if connected is True else connected}",
        f"Queue: {'NOT STARTED' if job_queue is None else 'ready'} (me: {max(q, 0)})",
        f"Bot id: {BOT_ID}",
        f"Username: {MAIN_BOT_USERNAME}",
        f"Target bot: {TARGET_BOT} ({src})",
        f"DB: {'MongoDB' if store._users is not None else 'local JSON'}",
        f"PUBLIC_URL: {PUBLIC_URL or 'MISSING'}",
    ]
    if same_bot:
        lines.append("")
        lines.append("⚠️ Target bot tumhara hi bot hai — TARGET_BOT galat set hai!")

    bot.send_message(message.chat.id, "\n".join(lines))


@bot.message_handler(commands=['alive', 'ping'])
def cmd_alive(message):
    bot.send_message(
        message.chat.id,
        f"✅ Bot zinda hai.\nInstance: {INSTANCE_ID}\nDB: {'MongoDB' if store._users is not None else 'local JSON'}",
    )


# ================= ADMIN PANEL =================
admin_state = {}


def _stats_text():
    try:
        s = store.stats()
    except Exception as e:
        return f"Stats fail: {e}"
    queue_len = job_queue.qsize() if job_queue is not None else 0
    return (
        "📊 **Bot Stats**\n\n"
        f"👥 **Total users:** {s['total']}\n"
        f"🆕 **Naye users (aaj):** {s['new_today']}\n"
        f"✅ **Abhi verified:** {s['verified']}\n"
        f"💎 **Premium active:** {s['premium']}\n\n"
        f"📥 **Total downloads:** {s['downloads']}\n"
        f"🧾 **Orders:** {s['orders']}\n"
        f"🕒 **Queue:** {queue_len}\n\n"
        f"🗄 DB: {'MongoDB' if store._users is not None else 'local JSON'}"
    )


def admin_panel_markup():
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("📊 Stats", callback_data="adm:stats"))
    markup.add(types.InlineKeyboardButton("📢 Broadcast", callback_data="adm:bc"))
    markup.add(types.InlineKeyboardButton("➕ Add Premium", callback_data="adm:add"))
    markup.add(types.InlineKeyboardButton("➖ Remove Premium", callback_data="adm:rem"))
    return markup


def _broadcast_worker(admin_chat_id, from_chat_id, message_id):
    ids = store.all_user_ids()
    ok = fail = 0
    for uid in ids:
        try:
            bot.copy_message(chat_id=uid, from_chat_id=from_chat_id, message_id=message_id)
            ok += 1
        except Exception:
            fail += 1
        time.sleep(0.06)
    bot.send_message(
        admin_chat_id,
        f"📢 **Broadcast done**\n\n✅ Sent: {ok}\n❌ Failed: {fail}\n👥 Total users: {len(ids)}",
        parse_mode="Markdown",
    )


@bot.message_handler(commands=['admin', 'panel'])
def admin_panel(message):
    if message.from_user.id != OWNER_ID:
        return
    bot.send_message(
        message.chat.id,
        "🛠 **Admin Panel**\n\nNeeche se option chuno:",
        reply_markup=admin_panel_markup(),
        parse_mode="Markdown",
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("adm:"))
def cb_admin(call):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "Sirf owner.", show_alert=True)
        return

    action = call.data.split(":", 1)[1]
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id

    if action == "stats":
        bot.send_message(chat_id, _stats_text(), parse_mode="Markdown")
    elif action == "bc":
        admin_state[call.from_user.id] = "broadcast"
        bot.send_message(
            chat_id,
            "📢 Jo message broadcast karna hai wo ab bhejo (text, photo, video — kuch bhi).\n\n"
            "Cancel karne ke liye /canceladmin",
        )
    elif action == "add":
        admin_state[call.from_user.id] = "addpremium"
        bot.send_message(
            chat_id,
            "➕ Format: `user_id days`\n\nJaise: `123456789 30`",
            parse_mode="Markdown",
        )
    elif action == "rem":
        admin_state[call.from_user.id] = "removepremium"
        bot.send_message(chat_id, "➖ Jis user ka premium hatana hai uska user_id bhejo.")


@bot.message_handler(commands=['canceladmin'])
def cancel_admin(message):
    if message.from_user.id != OWNER_ID:
        return
    admin_state.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "✅ Admin action cancel ho gaya.")


@bot.message_handler(
    content_types=['text', 'photo', 'video', 'document'],
    func=lambda m: m.from_user.id == OWNER_ID and m.from_user.id in admin_state,
)
def admin_input(message):
    action = admin_state.pop(message.from_user.id, None)
    chat_id = message.chat.id

    if action == "broadcast":
        bot.send_message(chat_id, "📢 Broadcast shuru ho gaya... result baad me bhejta hoon.")
        threading.Thread(
            target=_broadcast_worker,
            args=(chat_id, message.chat.id, message.message_id),
            daemon=True,
        ).start()
        return

    text = (message.text or "").strip()

    if action == "addpremium":
        parts = text.split()
        if len(parts) != 2:
            bot.send_message(chat_id, "❌ Format: user_id days — jaise `123456789 30`", parse_mode="Markdown")
            return
        try:
            uid, days = int(parts[0]), int(parts[1])
        except ValueError:
            bot.send_message(chat_id, "❌ Numbers hone chahiye. Jaise: `123456789 30`", parse_mode="Markdown")
            return
        until = grant_premium(uid, days)
        bot.send_message(
            chat_id,
            f"✅ {uid} ko {days} din ka premium diya.\nExpiry: {_ist(until)}",
        )
        try:
            bot.send_message(uid, f"💎 Premium activated! Valid till {until.strftime('%d %b %Y')}.")
        except Exception:
            pass
        return

    if action == "removepremium":
        try:
            uid = int(text)
        except ValueError:
            bot.send_message(chat_id, "❌ user_id number hona chahiye.")
            return
        revoke_premium(uid)
        bot.send_message(chat_id, f"✅ {uid} ka premium hata diya.")


@bot.message_handler(commands=['stats', 'users'])
def cmd_stats(message):
    if message.from_user.id != OWNER_ID:
        return
    bot.send_message(message.chat.id, _stats_text(), parse_mode="Markdown")


def _welcome_caption(name=""):
    return (
        "<blockquote>💫 <b>Welcome To Faphouse King Bot</b> 💫</blockquote>\n\n"
        "<blockquote expandable>📥 <b>How to use</b>\n"
        "1. Open <b>faphouse2.com</b>\n"
        "2. Open any video\n"
        "3. Tap <b>Share</b> ➜ <b>Copy link</b>\n"
        "      (ya thumbnail par long press ➜ Copy link address)\n"
        "4. Wahi link yahan bhej do — full HD video main bhej dunga</blockquote>\n\n"
        "✅ <b>Supported:</b> faphouse.com / faphouse2.com\n"
        "⚡ Fast • Reliable • Free\n\n"
        f"🎁 Pehle <b>{FREE_TRIAL_DOWNLOADS} videos free</b>, uske baad verify karke "
        f"<b>{ADS_REWARD_MINUTES} min unlimited</b>\n"
        "💎 /premium — no ads, unlimited"
    )


def send_welcome(chat_id, name=""):
    """Welcome text + hidden image link -> Telegram khud link-preview card banata
    hai (jaise King Bypass Bot me). Card pe click karne se image khulti hai."""
    caption = _welcome_caption(name or "boss")

    # Zero-width anchor: text me link dikhta nahi, par preview card banta hai
    text = caption + f'\n\n<a href="{WELCOME_IMG_URL}">&#8203;</a>'

    # Preview card ko text ke UPAR dikhane ke liye link_preview_options
    try:
        bot.send_message(
            chat_id,
            text,
            reply_markup=get_main_keyboard(chat_id),
            parse_mode="HTML",
            link_preview_options=types.LinkPreviewOptions(
                show_above_text=True, prefer_large_media=True
            ),
        )
        return
    except Exception as e:
        print(f"[welcome] preview msg fail (above_text): {e}")

    try:
        bot.send_message(
            chat_id,
            text,
            reply_markup=get_main_keyboard(chat_id),
            parse_mode="HTML",
        )
        return
    except Exception as e:
        print(f"[welcome] preview msg fail: {e}")

    # fallback: normal photo
    try:
        bot.send_photo(
            chat_id, WELCOME_IMG_URL,
            caption=caption,
            reply_markup=get_main_keyboard(chat_id),
            parse_mode="HTML",
        )
        return
    except Exception as e:
        print(f"[welcome] photo fail: {e}")

    bot.send_message(chat_id, caption, reply_markup=get_main_keyboard(chat_id), parse_mode="HTML")


@bot.message_handler(commands=['start'])
def start_command(message):
    register_user(message)
    name = getattr(message.from_user, "first_name", "") or "boss"

    # video jaisa: pehle "Checking Subscription..."
    checking_id = None
    try:
        checking = bot.send_message(message.chat.id, "⏳ <i>Checking Subscription...</i>",
                                    parse_mode="HTML")
        checking_id = getattr(checking, "message_id", None)
    except Exception as e:
        print(f"[join] checking msg fail: {e}")

    if not force_join_gate(message.chat.id, message.from_user.id, name):
        return

    if checking_id:
        try:
            bot.delete_message(message.chat.id, checking_id)
        except Exception:
            pass

    parts = (message.text or "").split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""
    if payload.startswith("verify_"):
        handle_verify_payload(message, payload[len("verify_"):])
        return

    asyncio.run_coroutine_threadsafe(_send_start_to_target(), loop)
    send_welcome(message.chat.id, name)


@bot.message_handler(func=lambda msg: msg.text == "📥 Download")
def handle_download_btn(message):
    text = (
        "📥 **Ready to Roll!**\n\n"
        "Bhai 2026 me bhi bot zinda hai — aur pehle se zyada fast! 😎\n"
        "Link daalo, download pakdo! 🚀\n\n"
        "✅ **Ye links supported hai:**\n"
        "• `faphouse.com` / `faphouse2.com` waale links\n\n"
        "👇 **Bas link paste karo aur dekhte jao!**"
    )
    markup = None
    if not is_premium(message.from_user.id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💎 Buy Premium", callback_data="premium_menu"))

    bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode="Markdown")

@bot.message_handler(func=lambda msg: msg.text == "📊 Status")
def handle_status_btn(message):
    uid = message.chat.id
    until = premium_until(uid)
    user = store.get_user(uid)

    if until:
        plan_line = _plan_line(until)
        usage_line = "Unlimited"
    else:
        plan_line = "🆓 Free"
        usage_line = (
            f"{usage_today(uid)}/{FREE_DAILY_LIMIT}"
            if FREE_DAILY_LIMIT > 0 else "Unlimited"
        )

    text = (
        "📊 **Live Status Dashboard**\n\n"
        f"🤖 **Bot:** {MAIN_BOT_NAME.replace('_', chr(92) + '_')}\n\n"
        "👤 **Aapka Profile:**\n"
        f"🏷 **Plan:** {plan_line}\n"
        f"📥 **Aaj ke downloads:** {usage_line}\n"
        f"🎁 **Downloads left:** {downloads_left_text(uid)}\n"
        f"✅ **Total Downloads:** {int(user.get('total_downloads', 0))}\n\n"
        "💡 _Download atak gaya? /cancel bhejo — sab reset!_"
    )
    markup = None
    if not until:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("💎 Buy Premium", callback_data="premium_menu"))

    bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode="Markdown")

def send_verify_gate(chat_id, reason="verify"):
    """Ads gate ka screen bhejo. Link na bane to fail-closed message."""
    link, _ = create_verify_link(chat_id)
    if not link:
        bot.send_message(
            chat_id,
            "⚠️ **Verification abhi available nahi hai.**\n\n"
            "Thodi der baad link dobara bhejo.",
            parse_mode="Markdown",
        )
        return

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton("🔓 Verify Now (Ads)", url=link))
    markup.add(types.InlineKeyboardButton("📺 How To Verify", url=TUT_VID))
    markup.add(types.InlineKeyboardButton(
        "💎 Go Premium (Unlimited)", callback_data="premium_menu"))

    if reason == "daily":
        text = f"🔒 **Aaj ki free limit ({FREE_DAILY_LIMIT}) khatam.**\n\n" \
               "Ads verify karke aur downloads paao, ya Premium lo."
    else:
        text = (
            f"🔒 **Aapke {FREE_TRIAL_DOWNLOADS} free videos khatam ho gaye!**\n\n"
            "Neeche wale link se ads complete karo aur "
            f"**{ADS_REWARD_MINUTES} minute ke liye unlimited downloads** paao.\n\n"
            "⚡ Ya phir Premium lo — unlimited, bina ads."
        )
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode="Markdown")


def begin_download(chat_id, url=None):
    """Link milte hi seedha loading screen + download shuru."""
    if not force_join_gate(chat_id, chat_id):
        return
    if url:
        user_requests[chat_id] = url
    url = user_requests.get(chat_id)
    if not url:
        bot.send_message(chat_id, "Pehle apna Faphouse link bhejo.")
        return

    allowed, info = consume_download(chat_id)
    if not allowed:
        send_verify_gate(chat_id, reason=info)
        return

    try:
        msg = bot.send_message(
            chat_id,
            _waiting_text(0),
            parse_mode="Markdown",
        )
        status_id = msg.message_id
    except Exception as e:
        print(f"[download] status msg fail: {e}")
        refund_download(chat_id, info)
        return

    start_spinner(chat_id, status_id)

    if job_queue is None:
        print("[download] job_queue ready nahi hai (userbot connect nahi hua)")
        stop_spinner(chat_id, status_id)
        refund_download(chat_id, info)
        _edit(
            chat_id,
            status_id,
            "⚠️ Downloader abhi start ho raha hai (userbot connect nahi hua).\n\n"
            "1 minute baad link dobara bhejo.",
        )
        return

    if not loop.is_running():
        print("[download] telethon loop band hai — restart kar rahe hain")
        _restart_userbot()
        stop_spinner(chat_id, status_id)
        refund_download(chat_id, info)
        _edit(
            chat_id,
            status_id,
            "⚠️ Downloader restart ho raha hai.\n\n30 second baad link dobara bhejo.",
        )
        return

    asyncio.run_coroutine_threadsafe(
        _enqueue_job({
            "url": url,
            "user_chat_id": chat_id,
            "call_msg_id": status_id,
            "refund_kind": info,
        }),
        loop,
    )


@bot.message_handler(func=lambda msg: msg.text and "http" in msg.text)
def handle_faphouse_link(message):
    begin_download(message.chat.id, message.text.strip())


@bot.callback_query_handler(func=lambda call: call.data == "download_video")
def process_download(call):
    """Purane messages ke buttons ke liye (ab naye flow me use nahi hota)."""
    bot.answer_callback_query(call.id, "⏳ Download shuru ho raha hai...")
    begin_download(call.message.chat.id)


# ================= INTERNAL ROUTING =================
def _owner_preview(user_id, chat_id, message_id, state):
    """Owner ko exact wahi video ka copy bhejo jo user ko gaya — thumbnail khud dekh lo."""
    if not DELIVERY_PREVIEW or state == "fail":
        return
    try:
        bot.send_message(OWNER_ID, f"👆 User {user_id} ko ye gaya (preview)")
        bot.copy_message(OWNER_ID, chat_id, message_id)
    except Exception as e:
        print(f"[deliver] preview fail: {e}")


def _delivery_status(user_id, msg_id, state):
    """Owner ko 1 line me batao ki thumbnail/caption laga ya nahi."""
    if not DELIVERY_ALERTS:
        return
    lines = {
        "cover": "✅ Thumbnail + caption laga diya",
        "caption": "⚠️ Thumbnail nahi laga, caption laga diya",
        "fail": "❌ Thumbnail + caption dono nahi lage",
    }
    try:
        bot.send_message(OWNER_ID, f"{lines.get(state, state)}\nUser: {user_id}\nMsg: {msg_id}")
    except Exception as e:
        print(f"[deliver] status notify fail: {e}")


def _finalize_delivery(chat_id, sent, markup, src=None, tries=5):
    """Target bot ka caption hatao aur apna lagao. Badi video pe Telegram edit
    reject kar deta hai (video abhi process ho rahi hoti hai), isliye retry.

    NOTE: bot.copy_message sirf message_id deta hai (video/caption fields nahi),
    isliye title/size/duration source message (src) se nikalte hain.
    """
    caption = build_video_caption(src if src is not None else sent)
    delays = [0, 4, 8, 12, 18]

    for attempt in range(tries):
        delay = delays[attempt] if attempt < len(delays) else 15
        if delay:
            time.sleep(delay)
        try:
            bot.edit_message_caption(
                caption=caption,
                chat_id=chat_id,
                message_id=sent.message_id,
                reply_markup=markup,
            )
            print(f"[deliver] caption set (try {attempt + 1})")
            _delivery_status(chat_id, sent.message_id, "caption")
            _owner_preview(chat_id, chat_id, sent.message_id, "caption")
            return
        except Exception as e:
            print(f"[deliver] caption try {attempt + 1} fail: {e}")

    print(f"[deliver] caption set nahi ho paaya (msg {sent.message_id})")
    _delivery_status(chat_id, sent.message_id, "fail")


@bot.message_handler(func=lambda msg: msg.text and msg.text.startswith("DELIVER "))
def handle_delivery(message):
    sender = getattr(message.from_user, "id", 0)
    if sender not in (OWNER_ID, USERBOT_ID):
        return

    try:
        target_user_id = int(message.text.split()[1])
        
        if not message.reply_to_message:
            return
            
        video_msg_id = message.reply_to_message.message_id
        
        markup = None
        if not is_premium(target_user_id):
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("💎 Buy Premium", callback_data="premium_menu"))

        sent = bot.copy_message(
            chat_id=target_user_id,
            from_chat_id=message.chat.id,
            message_id=video_msg_id,
            reply_markup=markup
        )

        # caption + cover background thread me lagao (retry ke saath) taaki
        # polling block na ho aur badi video "being processed" hone par bhi lag jaaye
        threading.Thread(
            target=_finalize_delivery,
            args=(target_user_id, sent, markup, message.reply_to_message),
            daemon=True,
        ).start()

        schedule_auto_delete(target_user_id, sent.message_id, AUTO_DELETE_SECONDS)
        
    except Exception as e:
        print(f"❌ Fatal Route Error: {e}")


# ================= ANTI-BYPASS GATEWAY + HTTP SERVER =================
GATEWAY_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Security Check</title>
<style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
font-family:Inter,system-ui,-apple-system,sans-serif;background:linear-gradient(135deg,#667eea,#764ba2);padding:16px}
.card{background:#fff;border-radius:20px;padding:26px 22px;max-width:400px;width:100%;
box-shadow:0 18px 40px rgba(0,0,0,.18)}
h1{font-size:20px;margin:0 0 6px;color:#1f2937}
p{color:#4b5563;font-size:14px;margin:0 0 16px}
ul{list-style:none;padding:0;margin:0}
li{font-size:14px;color:#6b7280;padding:7px 0}
li.ok{color:#059669}
.err{color:#dc2626;font-weight:600;font-size:14px}
</style></head>
<body><div class="card">
<h1>\U0001F512 Security Check</h1>
<p>Please wait, verifying your browser\u2026</p>
<ul id="steps"></ul>
<p id="status" style="margin-top:14px"></p>
</div>
<script>
(function(){
  var token = "__TOKEN__";
  var names = ["Browser check", "Automation check", "Device check", "Finalizing"];
  var list = document.getElementById("steps");
  var status = document.getElementById("status");
  function add(name){ var li=document.createElement("li"); li.textContent="\u23F3 "+name; list.appendChild(li); return li; }
  var ua = navigator.userAgent || "";
  var items = names.map(add);
  var envOk = !!ua && typeof window.fetch === "function";
  var wd = (navigator.webdriver === true) || /HeadlessChrome|PhantomJS|Selenium|puppeteer|playwright/i.test(ua);
  setTimeout(function(){
    items[0].textContent = (envOk?"\u2705 ":"\u274C ") + names[0]; items[0].className = envOk?"ok":"";
    items[1].textContent = (wd?"\u274C ":"\u2705 ") + names[1]; items[1].className = wd?"":"ok";
    items[2].textContent = "\u2705 " + names[2]; items[2].className = "ok";
    items[3].textContent = "\u2705 " + names[3]; items[3].className = "ok";
    if(!envOk || wd){
      status.innerHTML = '<span class="err">Verification failed. Bot se link dobara lo.</span>';
      return;
    }
    fetch("/r/" + encodeURIComponent(token) + "/go", {method:"POST"})
      .then(function(r){ return r.json(); })
      .then(function(d){
        if(d && d.ok && d.url){ window.location.replace(d.url); }
        else { status.innerHTML = '<span class="err">' + ((d && d.error) || "Verification failed.") + '</span>'; }
      })
      .catch(function(){ status.innerHTML = '<span class="err">Network error. Please try again.</span>'; });
  }, 1800);
})();
</script></body></html>"""

GATEWAY_EXPIRED_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Link Expired</title>
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
font-family:Inter,system-ui,-apple-system,sans-serif;background:linear-gradient(135deg,#667eea,#764ba2);padding:18px}
.card{background:#fff;border-radius:22px;padding:34px 24px;max-width:400px;width:100%;
text-align:center;box-shadow:0 18px 44px rgba(0,0,0,.22)}
.icon{font-size:52px;line-height:1;margin-bottom:14px}
h1{font-size:22px;margin:0 0 10px;color:#111827}
p{color:#6b7280;font-size:15px;line-height:1.55;margin:0 0 22px}
.btn{display:block;text-decoration:none;background:linear-gradient(135deg,#4f46e5,#7c3aed);
color:#fff;font-weight:700;padding:15px;border-radius:14px;font-size:16px;
box-shadow:0 8px 20px rgba(79,70,229,.35)}
.hint{margin-top:16px;font-size:13px;color:#9ca3af}
</style></head>
<body><div class="card">
<div class="icon">\u231B</div>
<h1>Link expired</h1>
<p>Ye verification link expire ho gaya ya pehle use ho chuka hai.<br>Naya link lene ke liye bot me <b>Verify Now</b> dabao.</p>
<a class="btn" href="__BOT__">\U0001F4F2 Open Bot</a>
<div class="hint">Ek link sirf ek baar chalta hai</div>
</div></body></html>"""


def _expired_page():
    return GATEWAY_EXPIRED_PAGE.replace(
        "__BOT__", f"https://t.me/{MAIN_BOT_USERNAME.lstrip('@')}"
    )


def _gateway_token_check(token):
    doc = store.get_token(token)
    if not doc:
        return False, "invalid"
    if doc.get("used") or doc.get("link_used"):
        return False, "already used"
    created_ts = int(doc.get("created_ts", 0) or 0)
    if created_ts and (time.time() - created_ts) > VERIFY_TOKEN_TTL_MIN * 60:
        return False, "expired"
    return True, ""


def _gateway_go(token):
    """Checks pass — token ko gateway_passed mark karo aur aage ka link do."""
    ok, why = _gateway_token_check(token)
    if not ok:
        print(f"[gateway] blocked token={token[:6]}... ({why})")
        return {"ok": False, "error": f"Link {why}. Bot se naya link lo."}

    doc = store.get_token(token)
    store.update_token(
        token, gateway_passed=True, link_used=True, link_used_ts=int(time.time())
    )
    print(f"[gateway] passed token={token[:6]}... mode={VERIFY_LINK_MODE}")

    if VERIFY_LINK_MODE == "page_first":
        ad_link = doc.get("ad_link")
        if not ad_link:
            return {"ok": False, "error": "Ad step ready nahi hai. Thodi der baad try karo."}
        return {"ok": True, "url": ad_link}

    return {
        "ok": True,
        "url": f"https://t.me/{MAIN_BOT_USERNAME.lstrip('@')}?start=verify_{token}",
    }


def run_dummy_server():
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib.parse import urlparse

    class Handler(BaseHTTPRequestHandler):
        def _plain(self, code, text):
            self.send_response(code)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(text.encode())

        def _html(self, code, html):
            self.send_response(code)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode())

        def _json(self, code, obj):
            self.send_response(code)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(obj).encode())

        def do_GET(self):
            path = urlparse(self.path).path
            parts = [p for p in path.split("/") if p]

            if parts and parts[0] in ("r", "v") and len(parts) >= 2:
                token = parts[1]
                if len(parts) >= 3 and parts[2] == "go":
                    self._json(200, _gateway_go(token))
                    return
                ok, _why = _gateway_token_check(token)
                if not ok:
                    self._html(410, _expired_page())
                    return
                self._html(200, GATEWAY_PAGE.replace("__TOKEN__", token))
                return

            self._plain(200, "Bot is running!")

        def do_POST(self):
            path = urlparse(self.path).path
            parts = [p for p in path.split("/") if p]

            # Anti-bypass gateway callback
            if len(parts) >= 3 and parts[0] in ("r", "v") and parts[2] == "go":
                self._json(200, _gateway_go(parts[1]))
                return

            # Razorpay webhook
            if path != "/razorpay-webhook":
                self._plain(404, "not found")
                return

            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            body = self.rfile.read(length) if length else b""
            signature = self.headers.get("X-Razorpay-Signature", "")

            if not _verify_webhook(body, signature):
                self._plain(400, "invalid signature")
                return

            self._plain(200, "ok")
            try:
                _handle_rzp_event(json.loads(body or b"{}"))
            except Exception as e:
                print(f"[webhook] handle fail: {e}")

        def log_message(self, *args):
            pass

    try:
        server = HTTPServer(('0.0.0.0', PORT), Handler)
        print(
            f"HTTP server on port {PORT} | webhook /razorpay-webhook | "
            f"gateway /r/<token> (mode={VERIFY_LINK_MODE}, PUBLIC_URL={'set' if PUBLIC_URL else 'MISSING'})"
        )
        server.serve_forever()
    except OSError:
        pass

threading.Thread(target=run_dummy_server, daemon=True).start()
# ====================================================

# ================= SINGLE-INSTANCE GUARD =================
# Render purani + nayi instance kuch der saath chalata hai. Dono getUpdates
# karengi to Telegram 409 Conflict dega. Ye lock ek waqt me sirf ek instance ko
# poll karne deta hai (heartbeat DB me rehta hai).
INSTANCE_ID = (
    os.environ.get('RENDER_INSTANCE_ID')
    or os.environ.get('INSTANCE_ID')
    or ''.join(random.choices("abcdefghijklmnop", k=8))
)
LOCK_KEY = "bot_polling_lock"
LOCK_STALE_SEC = int(os.environ.get('LOCK_STALE_SEC', '45'))
# Lock na mile to itni der baad bhi polling shuru kar do (bot dead na rahe)
LOCK_MAX_WAIT_SEC = int(os.environ.get('LOCK_MAX_WAIT_SEC', '60'))


def _heartbeat_loop():
    while True:
        try:
            store.set_kv(LOCK_KEY, {"instance_id": INSTANCE_ID, "heartbeat": int(time.time())})
        except Exception as e:
            print(f"[lock] heartbeat fail: {e}")
        time.sleep(15)


def acquire_polling_lock(wait_forever=True):
    """Lock lo. Purana instance zinda ho to thoda wait, par bot ko dead mat rakho:
    LOCK_MAX_WAIT_SEC ke baad polling shuru kar dete hain (409 aaye to retry hota hai).
    """
    started = time.time()
    while True:
        now = int(time.time())
        try:
            doc = store.get_kv(LOCK_KEY)
        except Exception as e:
            print(f"[lock] read fail: {e}")
            doc = {}

        holder = doc.get("instance_id")
        hb = int(doc.get("heartbeat", 0) or 0)
        stale = (now - hb) > LOCK_STALE_SEC

        if not holder or holder == INSTANCE_ID or stale:
            try:
                store.set_kv(LOCK_KEY, {"instance_id": INSTANCE_ID, "heartbeat": now})
            except Exception as e:
                print(f"[lock] write fail: {e}")
            print(f"[lock] polling lock mil gaya (instance {INSTANCE_ID})")
            return True

        waited = int(time.time() - started)
        if not wait_forever or waited >= LOCK_MAX_WAIT_SEC:
            print(
                f"[lock] {waited}s wait ke baad bhi lock nahi mila (holder {holder}) — "
                "phir bhi polling shuru kar rahe hain"
            )
            return False

        print(f"[lock] doosra instance ({holder}) abhi poll kar raha hai — wait ({waited}s)...")
        time.sleep(5)


# ================= KEEP-ALIVE (self ping) =================
# Render free service 15 min traffic na aaye to so jaati hai. Bot khud apne
# public URL ko har 8 minute me ping karta hai — ye inbound request hai,
# isliye service jaagti rehti hai aur auto-delete sweeper chalta rehta hai.
def _self_ping_loop():
    if not PUBLIC_URL:
        print("[keepalive] PUBLIC_URL set nahi hai — self-ping off (UptimeRobot pe depend karega)")
        return
    url = PUBLIC_URL + "/"
    print(f"[keepalive] self-ping chalu: {url} (har 5 min)")
    first = True
    while True:
        time.sleep(60 if first else 300)
        first = False
        try:
            r = requests.get(url, timeout=25)
            print(f"[keepalive] ping ok {r.status_code}")
        except Exception as e:
            print(f"[keepalive] ping fail: {e}")


threading.Thread(target=_self_ping_loop, daemon=True).start()


# ================= MAIN LOOP =================
if __name__ == "__main__":
    print(f"[boot] Main Bot is Live! (instance {INSTANCE_ID})")
    try:
        bot.remove_webhook()
    except Exception as e:
        print(f"[boot] remove_webhook fail: {e}")

    acquired = acquire_polling_lock()
    print(f"[boot] lock acquired={acquired} — heartbeat + polling shuru")
    threading.Thread(target=_heartbeat_loop, daemon=True).start()
    print("[boot] polling start ho raha hai...")

    while True:
        try:
            bot.infinity_polling(timeout=30, long_polling_timeout=30)
        except KeyboardInterrupt:
            print("\nBot stopped.")
            loop.stop()
            break
        except Exception as e:
            msg = str(e)
            if "409" in msg or "Conflict" in msg:
                print("[polling] 409 Conflict — koi doosri instance isi token pe chal rahi hai.")
                time.sleep(15)
                acquire_polling_lock()
                continue
            print(f"[fatal polling error] {msg} — 5 sec me restart ho raha hai...")
            time.sleep(5)
            continue
