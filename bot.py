#!/usr/bin/env python3
"""
TahsinKu — Sahabat Ngaji Digital
================================

A Telegram bot for reading, listening to, and practicing Qur'an
recitation (tahsin), built for Indonesian users.

Phase 1 features:
    /start              Welcome message
    /ayat               Verse of the day (ayat harian)
    /ayat 2:255         A specific verse (Arabic, transliteration,
                        Indonesian translation, and recitation audio)
    /surah 36           Surah info + full-surah murottal audio
    /murottal 36        Full-surah recitation audio
    /cari sabar         Search verses by Indonesian keyword
    /doa                A daily dua (doa harian)
    /jadwal [kota]      Prayer times (Kemenag method)
    /qari               Choose your default reciter (Mishary, Sudais, ...)
    /latihan 1:1        Recitation practice: the bot sends a verse and
                        the reciter's audio; reply with a voice note of
                        your reading and compare it with the reciter.
                        With AI correction configured (phase 2), the bot
                        transcribes your voice note and checks it
                        word by word against the verse.
    /bantuan            Help

Data sources (free APIs):
    - equran.id        Qur'an text, Indonesian translation (Kemenag),
                       per-verse and full-surah murottal audio
    - AlQuran Cloud    Keyword search in the Indonesian translation
    - Aladhan          Prayer times (Kemenag calculation method)

Author : M. Fais Musyarraf
License: MIT

Setup:
    1. Create a bot with @BotFather on Telegram and copy its token.
    2. Put the token in a `.env` file:  TELEGRAM_BOT_TOKEN=xxxx
    3. pip install -r requirements.txt
    4. python bot.py
"""

from __future__ import annotations

import difflib
import json
import logging
import os
import random
import re
import tempfile
import unicodedata
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

EQURAN_API = "https://equran.id/api/v2"
ALQURAN_CLOUD_API = "https://api.alquran.cloud/v1"
ALADHAN_API = "https://api.aladhan.com/v1"
CALC_METHOD = 20  # Kementerian Agama Republik Indonesia
DEFAULT_CITY = "Banda Aceh"
TIMEZONE = ZoneInfo("Asia/Jakarta")

# Reciters available from the equran.id API (audio keys "01".."06").
QARIS = {
    "01": "Abdullah Al-Juhany",
    "02": "Abdul Muhsin Al-Qasim",
    "03": "Abdurrahman as-Sudais",
    "04": "Ibrahim Al-Dossari",
    "05": "Misyari Rasyid Al-Afasi",
    "06": "Yasser Al-Dosari",
}
DEFAULT_QARI = "05"  # Misyari Rasyid Al-Afasi

SETTINGS_FILE = Path("user_settings.json")

# Curated well-known verses for the daily verse rotation (surah, ayat).
DAILY_VERSES = [
    (2, 152), (2, 153), (2, 186), (2, 255), (2, 286),
    (3, 139), (3, 160), (13, 28), (14, 7), (16, 97),
    (29, 69), (40, 60), (65, 3), (94, 5), (94, 6),
    (55, 13), (2, 45), (3, 200), (8, 46), (49, 13),
    (17, 82), (21, 87), (25, 74), (33, 41), (57, 4),
    (59, 22), (64, 11), (2, 216), (3, 159), (11, 88),
]

# A small built-in collection of daily duas.
DUAS = [
    {
        "title": "Doa Sebelum Tidur",
        "arabic": "بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا",
        "latin": "Bismika Allahumma amuutu wa ahyaa",
        "meaning": "Dengan nama-Mu ya Allah, aku mati dan aku hidup.",
    },
    {
        "title": "Doa Bangun Tidur",
        "arabic": "الْحَمْدُ لِلَّهِ الَّذِي أَحْيَانَا بَعْدَ مَا أَمَاتَنَا وَإِلَيْهِ النُّشُورُ",
        "latin": "Alhamdulillahil ladzii ahyaanaa ba'da maa amaatanaa wa ilaihin nusyuur",
        "meaning": "Segala puji bagi Allah yang menghidupkan kami setelah mematikan kami, dan kepada-Nya kami dibangkitkan.",
    },
    {
        "title": "Doa Sebelum Makan",
        "arabic": "اللَّهُمَّ بَارِكْ لَنَا فِيمَا رَزَقْتَنَا وَقِنَا عَذَابَ النَّارِ",
        "latin": "Allahumma baarik lanaa fiimaa razaqtanaa wa qinaa 'adzaaban naar",
        "meaning": "Ya Allah, berkahilah kami dalam rezeki yang Engkau berikan kepada kami dan peliharalah kami dari siksa neraka.",
    },
    {
        "title": "Doa Sesudah Makan",
        "arabic": "الْحَمْدُ لِلَّهِ الَّذِي أَطْعَمَنَا وَسَقَانَا وَجَعَلَنَا مُسْلِمِينَ",
        "latin": "Alhamdulillahil ladzii ath'amanaa wa saqaanaa wa ja'alanaa muslimiin",
        "meaning": "Segala puji bagi Allah yang telah memberi kami makan dan minum serta menjadikan kami orang-orang Islam.",
    },
    {
        "title": "Doa Masuk Masjid",
        "arabic": "اللَّهُمَّ افْتَحْ لِي أَبْوَابَ رَحْمَتِكَ",
        "latin": "Allahummaftah lii abwaaba rahmatik",
        "meaning": "Ya Allah, bukakanlah untukku pintu-pintu rahmat-Mu.",
    },
    {
        "title": "Doa Keluar Masjid",
        "arabic": "اللَّهُمَّ إِنِّي أَسْأَلُكَ مِنْ فَضْلِكَ",
        "latin": "Allahumma innii as'aluka min fadlik",
        "meaning": "Ya Allah, sesungguhnya aku memohon kepada-Mu sebagian dari karunia-Mu.",
    },
    {
        "title": "Doa Keluar Rumah",
        "arabic": "بِسْمِ اللَّهِ تَوَكَّلْتُ عَلَى اللَّهِ وَلَا حَوْلَ وَلَا قُوَّةَ إِلَّا بِاللَّهِ",
        "latin": "Bismillaahi tawakkaltu 'alallaahi wa laa haula wa laa quwwata illaa billaah",
        "meaning": "Dengan nama Allah, aku bertawakal kepada Allah. Tiada daya dan kekuatan kecuali dengan pertolongan Allah.",
    },
    {
        "title": "Doa Mohon Ilmu yang Bermanfaat",
        "arabic": "اللَّهُمَّ إِنِّي أَسْأَلُكَ عِلْمًا نَافِعًا وَرِزْقًا طَيِّبًا وَعَمَلًا مُتَقَبَّلًا",
        "latin": "Allahumma innii as'aluka 'ilman naafi'an wa rizqan thayyiban wa 'amalan mutaqabbalaa",
        "meaning": "Ya Allah, aku memohon kepada-Mu ilmu yang bermanfaat, rezeki yang baik, dan amal yang diterima.",
    },
    {
        "title": "Doa Kebaikan Dunia dan Akhirat",
        "arabic": "رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ",
        "latin": "Rabbanaa aatinaa fid dunyaa hasanah wa fil aakhirati hasanah wa qinaa 'adzaaban naar",
        "meaning": "Ya Tuhan kami, berilah kami kebaikan di dunia dan kebaikan di akhirat, dan peliharalah kami dari siksa neraka.",
    },
    {
        "title": "Doa Mohon Ampunan dan Rahmat",
        "arabic": "رَبِّ اغْفِرْ لِي وَارْحَمْنِي وَاهْدِنِي وَعَافِنِي وَارْزُقْنِي",
        "latin": "Rabbighfir lii warhamnii wahdinii wa 'aafinii warzuqnii",
        "meaning": "Ya Tuhanku, ampunilah aku, rahmatilah aku, berilah aku petunjuk, kesehatan, dan rezeki.",
    },
]

PRAYERS = [
    ("Imsak", "Imsak"), ("Fajr", "Subuh"), ("Sunrise", "Terbit"),
    ("Dhuhr", "Dzuhur"), ("Asr", "Ashar"), ("Maghrib", "Maghrib"),
    ("Isha", "Isya"),
]


# --------------------------------------------------------------------------- #
# Settings storage
# --------------------------------------------------------------------------- #


def load_settings() -> dict:
    if SETTINGS_FILE.exists():
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            logger.warning("Could not read %s, starting fresh.", SETTINGS_FILE)
    return {}


def save_settings(settings: dict) -> None:
    SETTINGS_FILE.write_text(
        json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def user_cfg(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> dict:
    settings = context.application.bot_data["settings"]
    return settings.setdefault(str(user_id), {})


# --------------------------------------------------------------------------- #
# API helpers
# --------------------------------------------------------------------------- #


def fetch_surah(number: int) -> dict:
    """Fetch one surah (with all verses) from equran.id."""
    response = requests.get(f"{EQURAN_API}/surat/{number}", timeout=20)
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != 200:
        raise RuntimeError(f"equran.id error: {payload.get('message')}")
    return payload["data"]


def fetch_surah_list() -> list[dict]:
    response = requests.get(f"{EQURAN_API}/surat", timeout=20)
    response.raise_for_status()
    return response.json()["data"]


def search_verses(keyword: str, limit: int = 5) -> list[dict]:
    """Keyword search in the Indonesian translation (AlQuran Cloud)."""
    response = requests.get(
        f"{ALQURAN_CLOUD_API}/search/{keyword}/all/id.indonesian",
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != 200:
        return []
    return payload["data"]["matches"][:limit]


def fetch_prayer_times(city: str) -> dict:
    stamp = datetime.now(TIMEZONE).strftime("%d-%m-%Y")
    response = requests.get(
        f"{ALADHAN_API}/timingsByCity/{stamp}",
        params={"city": city, "country": "Indonesia", "method": CALC_METHOD},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != 200:
        raise RuntimeError(f"Aladhan error: {payload.get('status')}")
    return payload["data"]


# --------------------------------------------------------------------------- #
# Formatting helpers
# --------------------------------------------------------------------------- #

VERSE_REF_RE = re.compile(r"^(\d{1,3})[:\s](\d{1,3})$")


def parse_verse_ref(text: str) -> tuple[int, int] | None:
    match = VERSE_REF_RE.match(text.strip())
    if not match:
        return None
    surah, ayat = int(match.group(1)), int(match.group(2))
    if 1 <= surah <= 114 and ayat >= 1:
        return surah, ayat
    return None


def format_verse(surah: dict, ayat: dict) -> str:
    return (
        f"📖 *QS. {surah['namaLatin']} ({surah['nomor']}): {ayat['nomorAyat']}*\n\n"
        f"{ayat['teksArab']}\n\n"
        f"_{ayat['teksLatin']}_\n\n"
        f"\"{ayat['teksIndonesia']}\""
    )


def daily_verse_ref(today: date) -> tuple[int, int]:
    """Deterministic verse of the day (same for everyone on that date)."""
    index = today.toordinal() % len(DAILY_VERSES)
    return DAILY_VERSES[index]


# --------------------------------------------------------------------------- #
# Handlers: general
# --------------------------------------------------------------------------- #


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    name = update.effective_user.first_name
    await update.message.reply_text(
        f"Assalamu'alaikum, {name}! 🕌\n\n"
        "Aku *TahsinKu*, sahabat ngaji digitalmu. Aku bisa membantu "
        "kamu membaca, mendengarkan, dan melatih bacaan Al-Quran.\n\n"
        "Perintah yang bisa kamu pakai:\n"
        "/ayat — ayat harian\n"
        "/ayat 2:255 — ayat tertentu (mis. Ayat Kursi)\n"
        "/surah 36 — info surah + audio murottal\n"
        "/murottal 36 — audio murottal satu surah\n"
        "/cari sabar — cari ayat berdasarkan kata kunci\n"
        "/doa — doa harian\n"
        "/jadwal — jadwal sholat\n"
        "/qari — pilih qari favoritmu\n"
        "/latihan 1:1 — latihan membaca, kirim voice note bacaanmu\n"
        "/bantuan — bantuan",
        parse_mode=ParseMode.MARKDOWN,
    )


async def bantuan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await start(update, context)


# --------------------------------------------------------------------------- #
# Handlers: verses
# --------------------------------------------------------------------------- #


async def _send_verse(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    surah_no: int,
    ayat_no: int,
    *,
    heading: str | None = None,
) -> None:
    cfg = user_cfg(context, update.effective_user.id)
    qari = cfg.get("qari", DEFAULT_QARI)
    try:
        surah = fetch_surah(surah_no)
    except (requests.RequestException, RuntimeError) as exc:
        logger.warning("fetch_surah failed: %s", exc)
        await update.message.reply_text(
            "Maaf, data ayat tidak bisa diambil sekarang. Coba lagi nanti, ya."
        )
        return

    verses = {a["nomorAyat"]: a for a in surah["ayat"]}
    ayat = verses.get(ayat_no)
    if ayat is None:
        await update.message.reply_text(
            f"Surah {surah['namaLatin']} hanya memiliki "
            f"{surah['jumlahAyat']} ayat."
        )
        return

    text = format_verse(surah, ayat)
    if heading:
        text = f"{heading}\n\n{text}"
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

    audio_url = (ayat.get("audio") or {}).get(qari)
    if audio_url:
        await update.message.reply_audio(
            audio=audio_url,
            title=f"QS. {surah['namaLatin']} ayat {ayat_no}",
            performer=QARIS[qari],
        )


async def ayat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    arg = " ".join(context.args).strip()
    if not arg:
        surah_no, ayat_no = daily_verse_ref(datetime.now(TIMEZONE).date())
        await _send_verse(
            update, context, surah_no, ayat_no, heading="🌅 *Ayat Harian*"
        )
        return
    ref = parse_verse_ref(arg)
    if ref is None:
        await update.message.reply_text(
            "Formatnya: /ayat <surah>:<ayat>, contoh /ayat 2:255. "
            "Atau ketik /ayat saja untuk ayat harian."
        )
        return
    await _send_verse(update, context, ref[0], ref[1])


async def surah(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    arg = " ".join(context.args).strip()
    number = None
    if arg.isdigit() and 1 <= int(arg) <= 114:
        number = int(arg)
    elif arg:
        try:
            for item in fetch_surah_list():
                if item["namaLatin"].lower() == arg.lower():
                    number = item["nomor"]
                    break
        except requests.RequestException:
            number = None
    if number is None:
        await update.message.reply_text(
            "Formatnya: /surah <nomor atau nama>, contoh /surah 36 "
            "atau /surah Yasin."
        )
        return

    cfg = user_cfg(context, update.effective_user.id)
    qari = cfg.get("qari", DEFAULT_QARI)
    try:
        data = fetch_surah(number)
    except (requests.RequestException, RuntimeError):
        await update.message.reply_text(
            "Maaf, data surah tidak bisa diambil sekarang. Coba lagi nanti, ya."
        )
        return

    await update.message.reply_text(
        f"📖 *Surah {data['namaLatin']}* ({data['nama']})\n"
        f"Artinya: {data['arti']}\n"
        f"Jumlah ayat: {data['jumlahAyat']} · Diturunkan di {data['tempatTurun']}\n\n"
        f"Baca ayat tertentu dengan /ayat {number}:1, "
        f"atau dengarkan murottalnya di bawah ini 👇",
        parse_mode=ParseMode.MARKDOWN,
    )
    audio_url = (data.get("audioFull") or {}).get(qari)
    if audio_url:
        await update.message.reply_audio(
            audio=audio_url,
            title=f"Surah {data['namaLatin']} (full)",
            performer=QARIS[qari],
        )


async def murottal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await surah(update, context)


async def cari(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyword = " ".join(context.args).strip()
    if not keyword:
        await update.message.reply_text(
            "Formatnya: /cari <kata kunci>, contoh /cari sabar"
        )
        return
    try:
        matches = search_verses(keyword)
    except requests.RequestException:
        matches = []
    if not matches:
        await update.message.reply_text(
            f"Tidak ditemukan ayat dengan kata \"{keyword}\" "
            "di terjemahan Indonesia."
        )
        return
    lines = [f"🔍 *Hasil pencarian: {keyword}*\n"]
    for m in matches:
        lines.append(
            f"• *QS. {m['surah']['englishName']} "
            f"({m['surah']['number']}): {m['numberInSurah']}* — {m['text']}"
        )
    lines.append("\nBaca lengkapnya dengan /ayat <surah>:<ayat>.")
    await update.message.reply_text(
        "\n".join(lines)[:4000], parse_mode=ParseMode.MARKDOWN
    )


async def doa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    item = random.choice(DUAS)
    await update.message.reply_text(
        f"🤲 *{item['title']}*\n\n"
        f"{item['arabic']}\n\n"
        f"_{item['latin']}_\n\n"
        f"\"{item['meaning']}\"",
        parse_mode=ParseMode.MARKDOWN,
    )


# --------------------------------------------------------------------------- #
# Handlers: prayer times & qari selection
# --------------------------------------------------------------------------- #


async def jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cfg = user_cfg(context, update.effective_user.id)
    city = " ".join(context.args).strip() or cfg.get("city", DEFAULT_CITY)
    try:
        data = fetch_prayer_times(city)
    except (requests.RequestException, RuntimeError):
        await update.message.reply_text(
            f"Maaf, jadwal sholat untuk \"{city}\" tidak bisa diambil. "
            "Periksa ejaan nama kotanya, ya."
        )
        return
    timings = data["timings"]
    hijri = data["date"]["hijri"]
    lines = [
        "🕌 *Jadwal Sholat Hari Ini*",
        f"📍 {city.title()}, Indonesia",
        f"🗓️ {hijri['day']} {hijri['month']['en']} {hijri['year']} H",
        "",
    ]
    for key, label in PRAYERS:
        lines.append(f"🕐 *{label}* — {timings[key].strip()[:5]}")
    lines.append("\n_Metode: Kementerian Agama RI_")
    await update.message.reply_text(
        "\n".join(lines), parse_mode=ParseMode.MARKDOWN
    )


async def qari(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cfg = user_cfg(context, update.effective_user.id)
    current = cfg.get("qari", DEFAULT_QARI)
    keyboard = [
        [
            InlineKeyboardButton(
                ("✅ " if code == current else "") + name,
                callback_data=f"qari:{code}",
            )
        ]
        for code, name in QARIS.items()
    ]
    await update.message.reply_text(
        "🎙️ Pilih qari favoritmu untuk audio murottal:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def qari_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    code = query.data.split(":", 1)[1]
    if code not in QARIS:
        return
    cfg = user_cfg(context, update.effective_user.id)
    cfg["qari"] = code
    save_settings(context.application.bot_data["settings"])
    await query.edit_message_text(
        f"✅ Qari favoritmu sekarang *{QARIS[code]}*. "
        "Audio ayat dan murottal berikutnya akan memakai suara beliau.",
        parse_mode=ParseMode.MARKDOWN,
    )



# --------------------------------------------------------------------------- #
# AI recitation correction (phase 2)
# --------------------------------------------------------------------------- #
#
# The user's voice note is transcribed with Whisper (Arabic) and compared
# word by word with the expected verse text. Two free options:
#   1. Groq API (recommended): set GROQ_API_KEY in .env — free tier,
#      fast, no heavy download. Get a key at https://console.groq.com
#   2. Local faster-whisper: `pip install faster-whisper`, runs offline
#      on your own computer (first run downloads the model).
# If neither is configured, the bot falls back to phase-1 behaviour
# (reciter comparison only).

# Arabic diacritics (tashkeel) and tatweel to strip before comparing.
_DIACRITICS_RE = re.compile(r"[\u064b-\u0652\u0670\u0640]")
_LETTER_MAP = str.maketrans({
    "إ": "ا", "أ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي",
})


def normalize_arabic(text: str) -> list[str]:
    """Normalize Arabic text into comparable words (no diacritics)."""
    text = unicodedata.normalize("NFC", text)
    text = _DIACRITICS_RE.sub("", text)
    text = text.translate(_LETTER_MAP)
    text = re.sub(r"[^\u0621-\u064a\s]", " ", text)
    return [w for w in text.split() if w]


def compare_recitation(expected_text: str, transcript: str) -> dict:
    """Word-by-word comparison of a recitation against the verse text."""
    expected = normalize_arabic(expected_text)
    heard = normalize_arabic(transcript)
    matcher = difflib.SequenceMatcher(a=expected, b=heard, autojunk=False)
    correct, missing, wrong = [], [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            correct.extend(expected[i1:i2])
        elif tag == "delete":
            missing.extend(expected[i1:i2])
        elif tag == "replace":
            wrong.extend(zip(expected[i1:i2], heard[j1:j2]))
            if (i2 - i1) > (j2 - j1):
                missing.extend(expected[i1 + (j2 - j1):i2])
        # "insert" = extra words the user added; ignored for scoring.
    score = round(100 * len(correct) / len(expected)) if expected else 0
    return {
        "score": score,
        "total": len(expected),
        "correct": len(correct),
        "missing": missing,
        "wrong": wrong,
        "heard": heard,
    }


def transcribe_voice(file_path: str) -> str | None:
    """Transcribe an Arabic voice note with Whisper. None if unavailable."""
    groq_key = os.getenv("GROQ_API_KEY", "")
    if groq_key:
        try:
            from groq import Groq

            client = Groq(api_key=groq_key)
            with open(file_path, "rb") as audio:
                result = client.audio.transcriptions.create(
                    file=audio,
                    model="whisper-large-v3",
                    language="ar",
                )
            return result.text
        except Exception as exc:  # noqa: BLE001 - report and fall back
            logger.warning("Groq transcription failed: %s", exc)
            return None
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    try:
        model = WhisperModel(
            os.getenv("WHISPER_MODEL", "small"), device="cpu",
            compute_type="int8",
        )
        segments, _info = model.transcribe(file_path, language="ar")
        return " ".join(segment.text for segment in segments).strip()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Local Whisper transcription failed: %s", exc)
        return None


def format_correction(result: dict) -> str:
    score = result["score"]
    if score >= 90:
        verdict = "🌟 *Masya Allah, bacaanmu sangat baik!*"
    elif score >= 70:
        verdict = "👏 *Bagus! Sedikit lagi menuju sempurna.*"
    elif score >= 50:
        verdict = "💪 *Terus berlatih, kamu sudah di jalur yang benar.*"
    else:
        verdict = "🌱 *Tidak apa-apa, semua penghafal mulai dari sini. Coba lagi pelan-pelan.*"
    lines = [
        "🤖 *Hasil Koreksi AI*",
        "",
        verdict,
        f"Skor kata benar: *{score}%* ({result['correct']} dari {result['total']} kata)",
    ]
    if result["missing"]:
        lines.append(
            "\n⚠️ Kata yang terlewat: " + "، ".join(result["missing"])
        )
    if result["wrong"]:
        pairs = "، ".join(
            f"{heard} ← seharusnya {expected}"
            for expected, heard in result["wrong"]
        )
        lines.append(f"\n🔁 Kata yang berbeda: {pairs}")
    lines.append(
        "\n_Catatan: koreksi AI memeriksa kata yang terbaca, belum "
        "menilai tajwid secara detail. Tetap dengarkan qari dan "
        "berguru langsung untuk penyempurnaan._"
    )
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Handlers: recitation practice (tahsin)
# --------------------------------------------------------------------------- #


async def latihan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    arg = " ".join(context.args).strip() or "1:1"
    ref = parse_verse_ref(arg)
    if ref is None:
        await update.message.reply_text(
            "Formatnya: /latihan <surah>:<ayat>, contoh /latihan 1:1"
        )
        return
    cfg = user_cfg(context, update.effective_user.id)
    cfg["latihan"] = {"surah": ref[0], "ayat": ref[1]}
    save_settings(context.application.bot_data["settings"])

    await update.message.reply_text(
        "🎙️ *Mode Latihan Bacaan*\n\n"
        "Dengarkan dulu contoh bacaan qari di bawah ini, lalu kirim "
        "*voice note* bacaanmu untuk ayat yang sama. Setelah itu aku "
        "kirim lagi audio qari-nya supaya kamu bisa membandingkan "
        "bacaanmu dengan bacaan yang benar.\n\n"
        "Kalau koreksi AI aktif, aku juga akan memeriksa bacaanmu "
        "kata per kata.",
        parse_mode=ParseMode.MARKDOWN,
    )
    await _send_verse(update, context, ref[0], ref[1])


async def voice_received(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cfg = user_cfg(context, update.effective_user.id)
    pending = cfg.get("latihan")
    if not pending:
        await update.message.reply_text(
            "Terima kasih voice note-nya! Kalau mau latihan membaca, "
            "ketik dulu /latihan 1:1 (atau ayat lain), dengarkan contoh "
            "qari-nya, lalu kirim bacaanmu."
        )
        return
    cfg.pop("latihan", None)
    save_settings(context.application.bot_data["settings"])
    surah_no, ayat_no = pending["surah"], pending["ayat"]

    await update.message.reply_text(
        "👏 *Bacaanmu sudah kuterima!* Sebentar, aku periksa dulu...",
        parse_mode=ParseMode.MARKDOWN,
    )

    # Download the voice note and transcribe it (phase 2 AI correction).
    transcript = None
    tmp_path = None
    try:
        voice_file = await context.bot.get_file(update.message.voice.file_id)
        with tempfile.NamedTemporaryFile(
            suffix=".ogg", delete=False
        ) as tmp:
            tmp_path = tmp.name
        await voice_file.download_to_drive(tmp_path)
        transcript = transcribe_voice(tmp_path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Voice download/transcription failed: %s", exc)
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)

    if transcript:
        try:
            surah = fetch_surah(surah_no)
            ayat = next(
                a for a in surah["ayat"] if a["nomorAyat"] == ayat_no
            )
            result = compare_recitation(ayat["teksArab"], transcript)
            await update.message.reply_text(
                format_correction(result), parse_mode=ParseMode.MARKDOWN
            )
        except (requests.RequestException, RuntimeError, StopIteration) as exc:
            logger.warning("Correction comparison failed: %s", exc)
            transcript = None

    if not transcript:
        await update.message.reply_text(
            "Koreksi AI belum aktif di bot ini, jadi kali ini kita "
            "bandingkan manual dulu ya. Dengarkan lagi bacaan qari "
            "untuk ayat yang sama di bawah ini, lalu bandingkan "
            "dengan bacaanmu: makhraj, panjang-pendek, dan dengungnya.",
        )

    await update.message.reply_text(
        "🎧 Ini contoh bacaan qari-nya. Mau latihan lagi? "
        "Ketik /latihan <surah>:<ayat>.",
    )
    await _send_verse(update, context, surah_no, ayat_no)


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #


def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN is not set. Create a bot with @BotFather, "
            "then put its token in a .env file (see .env.example)."
        )

    app = Application.builder().token(token).build()
    app.bot_data["settings"] = load_settings()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("bantuan", bantuan))
    app.add_handler(CommandHandler("ayat", ayat))
    app.add_handler(CommandHandler("surah", surah))
    app.add_handler(CommandHandler("murottal", murottal))
    app.add_handler(CommandHandler("cari", cari))
    app.add_handler(CommandHandler("doa", doa))
    app.add_handler(CommandHandler("jadwal", jadwal))
    app.add_handler(CommandHandler("qari", qari))
    app.add_handler(CommandHandler("latihan", latihan))
    app.add_handler(CallbackQueryHandler(qari_chosen, pattern=r"^qari:"))
    app.add_handler(MessageHandler(filters.VOICE, voice_received))

    logger.info("TahsinKu bot is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()
