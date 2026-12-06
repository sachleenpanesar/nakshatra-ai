# ✨ NakshatraAI — Open-Source Vedic Astrology & AI Jyotish Platform

**Created & Engineered by [Sachleen Panesar](https://github.com)**

**NakshatraAI** is an open-source, production-ready Vedic Astrology (Jyotish) web application powered by **Swiss Ephemeris** and **Google Gemini AI**. It combines classical Parashari astronomical calculations with an interactive, glassmorphic dark-cosmos interface.

---

## 🌟 Features

- **Interactive Kundli & Divisional Charts:** North & South Indian SVG diagrams for **D1 Rashi (Lagna)** and **D9 Navamsa**, plus a toggleable **Live Gochar\*** planetary transit overlay.
- **Classical Jyotish Engine:**
  - **Shadbala** planetary strength meters & dignity badges (*Exalted, Own Sign, Debilitated, Retrograde*).
  - **Combustion (*Asta*)**, **Planetary War (*Graha Yuddha*)**, and **Bhava Chalit** house shifts.
  - **120-Year Vimshottari Dasha** explorer and **30-Year Saturn Sade Sati** timeline.
- **Parashari Remedies & Safe Gemstone Filter:** Distinguishes **Yogakaraka** and **Functional Benefic** planets from 6/8/12 Dusthana lords before recommending gemstones, Bija mantras, and charity.
- **Cosmic Sage AI Consultation:** Scrollable, per-chart AI assistant with persistent Q&A history, multilingual support (*English, Hindi, Polish, Tamil, Bengali, Spanish*), voice input, and audio playback.
- **Horary, Muhurta & Compatibility:**
  - **Prashna Kundli:** Live moment-based Vedic horary readings.
  - **Muhurta Finder:** 7-day auspicious Panchanga window scanner.
  - **36-Point Ashtakoota Matching:** Full Gun Milan compatibility with Bhakoot, Nadi & Gana checks.
  - **Annual Varshaphala:** Solar Return chart and Muntha progression.
  - **Downloadable AI PDF Report:** Complete horoscope dossier generated via ReportLab + Gemini AI.

---

## 📸 Screenshots

### Home & Live Panchanga Bento
![Home](Screenshots/home.png)

### Cosmic Sage AI Consultation
![AI Sage](Screenshots/AI.png)

### Ashtakoota Kundali Matching
![Compatibility](Screenshots/compatibility.png)

---

## 🚀 Quick Start

### Option 1: Run with Docker (Recommended)
\\\ash
cp .env.example .env
# Add your GEMINI_API_KEY inside .env
docker compose up -d --build
\\\
Open **\http://localhost:8000\** in your browser.

### Option 2: Run Locally with Python 3.11+
\\\ash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python wsgi.py
\\\

---

## ⚙️ Environment Variables

| Variable | Required | Description |
| :--- | :---: | :--- |
| \GEMINI_API_KEY\ | Yes | Google Gemini API key for Cosmic Sage AI & Prashna readings |
| \SECRET_KEY\ | Yes | Flask session signing secret |
| \REDIS_URL\ | No | Redis connection URL (falls back to in-memory sessions if omitted) |
| \APP_ENV\ | No | Set to \production\ when deploying online |

---

## 📄 License

This project is open source under the **MIT License** — see the [LICENSE](LICENSE) file for details.
