# 🕌 TahsinKu — Sahabat Ngaji Digital

> 📱 **Prefer a web app?** Try [TahsinKu Web](https://musyarraf.github.io/tahsinku-web/) — installable like an APK, no Play Store needed. Source: [musyarraf/tahsinku-web](https://github.com/musyarraf/tahsinku-web)

A Telegram bot for **reading, listening to, and practicing Qur'an recitation (tahsin)**, built for Indonesian users. Read verses with the Kemenag translation, listen to murottal from well-known Arab reciters, and practice your own reading by voice note.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat-square&logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot-26A5E4?style=flat-square&logo=telegram&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

## Features

- 🌅 **Ayat harian** — a verse of the day with translation and recitation audio
- 📖 **Read any verse** — Arabic text, transliteration, Indonesian translation (Kemenag), and per-verse audio
- 🎧 **Full-surah murottal** — listen to a complete surah recitation
- 🎙️ **Choose your reciter** — Misyari Rasyid Al-Afasi, Abdurrahman as-Sudais, Abdullah Al-Juhany, Abdul Muhsin Al-Qasim, Ibrahim Al-Dossari, or Yasser Al-Dosari
- 🔍 **Keyword search** — find verses by Indonesian keyword
- 🤲 **Doa harian** — daily duas with Arabic, transliteration, and meaning
- 🕌 **Jadwal sholat** — prayer times with the Kemenag calculation method
- 🎤 **Latihan bacaan (tahsin practice)** — listen to the reciter, send a voice note of your own reading, and get **AI word-by-word correction** (score, missing words, different words) plus the reciter's audio for comparison
- 📈 **Khatam tracker** — mark your last-read verse, see progress percentage and reading streak, set a khatam target
- 🧠 **Hafalan tracker** — record memorized surahs and get daily murojaah (review) suggestions
- 🎓 **Belajar tajwid** — bite-size lessons: nun mati, mim mati, mad, qalqalah, ghunnah, alif lam
- ❓ **Kuis Quran** — guess the surah from a verse translation, with score tracking
- 🎯 **Ayat per tema** — curated verses on patience, gratitude, sustenance, repentance, and more
- 💡 **Pencarian makna** — describe what you feel ("aku lagi gelisah") and get verses that speak to it

## Roadmap

- **Phase 1 ✅** Reading, listening, search, duas, prayer times, voice-note practice with reciter comparison
- **Phase 2 ✅** Automatic AI correction of your recitation — Whisper speech recognition checks your voice note word by word against the verse
- **Phase 3 ✅** Khatam & hafalan tracker with murojaah reminders, tajwid lessons, Qur'an quiz
- **Phase 4 ✅** Theme-based and meaning-aware verse search ("aku lagi gelisah" → verses for a troubled heart)
- **Next ideas:** deeper tajwid-level AI feedback, memorization scheduling, web companion app

## Commands

| Command | Description |
| --- | --- |
| `/start` | Welcome message |
| `/ayat` | Verse of the day |
| `/ayat 2:255` | A specific verse (e.g. Ayat Kursi) |
| `/surah 36` | Surah info + full-surah murottal |
| `/murottal 36` | Full-surah recitation audio |
| `/cari sabar` | Search verses by keyword |
| `/doa` | A daily dua |
| `/jadwal` | Prayer times (add a city: `/jadwal Medan`) |
| `/qari` | Choose your default reciter |
| `/latihan 1:1` | Recitation practice with AI correction |
| `/khatam` | Khatam progress & reading streak |
| `/tandai 2:100` | Mark your last-read verse |
| `/target 30` | Set a khatam target (days) |
| `/hafal 36` | Mark a surah as memorized |
| `/hafalan` | Your memorization progress |
| `/murojaah` | Today's review suggestion |
| `/tajwid` | Tajwid lessons |
| `/kuis` | Guess-the-surah quiz |
| `/tema` | Verses by theme |
| `/makna aku lagi gelisah` | Meaning-based verse search |
| `/bantuan` | Help |

## How to Run Your Own

### Step 1 — Create your bot on Telegram

1. Open Telegram and search for **@BotFather**.
2. Send `/newbot`, choose a display name (e.g. `TahsinKu`), then a unique username ending in `bot` (e.g. `tahsinku_bot`).
3. Copy the **token** BotFather gives you and keep it secret.

### Step 2 — Install Python

Check with `python --version` (3.9 or newer). If needed, download from [python.org](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"** on Windows.

### Step 3 — Download the code

```bash
git clone https://github.com/musyarraf/tahsinku.git
cd tahsinku
```

Or use the green **Code → Download ZIP** button on this page and extract it.

### Step 4 — Install the dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 5 — Add your bot token (and AI correction key)

Copy `.env.example` to `.env` and paste your real token:

```env
TELEGRAM_BOT_TOKEN=123456789:AAE_your_real_token_here
GROQ_API_KEY=your_groq_api_key_here
```

The `GROQ_API_KEY` enables **phase 2 AI recitation correction**: when a user sends a voice note in `/latihan` mode, the bot transcribes it with Whisper and checks it word by word against the verse. Get a free key at [console.groq.com](https://console.groq.com) (sign up → API Keys → Create API Key). Without it, the bot still works — practice mode falls back to reciter comparison only. Alternatively, install `faster-whisper` to run speech recognition locally and offline.

Never share this token or upload the `.env` file — the included `.gitignore` already prevents it from being committed.

### Step 6 — Run the bot

```bash
python bot.py
```

Keep the terminal open while the bot runs. Press `Ctrl+C` to stop.

### Step 7 — Try it in Telegram

Open your bot, send `/start`, then try `/ayat`, `/surah 36`, and `/latihan 1:1`.

### Troubleshooting

| Problem | Fix |
| --- | --- |
| `TELEGRAM_BOT_TOKEN is not set` | The `.env` file is missing or misnamed (e.g. `.env.txt`). It must be exactly `.env`, next to `bot.py`. |
| `ModuleNotFoundError: No module named 'telegram'` | Run Step 4 again inside the project folder. |
| Bot does not reply | The program is not running, or the token is wrong. Check the terminal and `.env`. |
| `pip` blocked / not recognized | Use `python -m pip install -r requirements.txt`. |

## Data Sources

All data comes from free public APIs — no API keys required:

- [equran.id](https://equran.id) — Qur'an text, Kemenag Indonesian translation, per-verse and full-surah murottal audio
- [AlQuran Cloud](https://alquran.cloud) — keyword search in the Indonesian translation
- [Aladhan](https://aladhan.com/prayer-times-api) — prayer times (Kemenag calculation method)

## Tech Stack

- Python
- [python-telegram-bot](https://python-telegram-bot.org/)
- Requests · python-dotenv

## Author

**M. Fais Musyarraf** — Information Technology, UIN Ar-Raniry Banda Aceh

## License

[MIT](LICENSE)
