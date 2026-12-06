# ✨ NakshatraAI — Vedic Astrology & AI Jyotish Platform

**Created & Engineered by [Sachleen Panesar](https://github.com)**

NakshatraAI is an open-source, production-ready Vedic Astrology web application powered by **Swiss Ephemeris** and **Google Gemini AI**. It combines classical Parashari Jyotish calculations with an interactive, glassmorphic dark-cosmos interface.

## 🌟 Key Features
- **Interactive Kundli & Divisional Charts:** North & South Indian SVG charts for **D1 Rashi (Lagna)** and **D9 Navamsa**, plus a **Live Gochar\*** planetary transit overlay.
- **Classical Jyotish Precision:** **Shadbala** planetary strength meters, **Combustion (Asta)**, **Planetary War (Graha Yuddha)**, **Bhava Chalit** house shifts, and a **30-Year Saturn Sade Sati Timeline**.
- **Parashari Remedies & Gemstone Safety:** Automatically filters **Yogakaraka** and **Functional Benefic** planets from 6/8/12 Dusthana lords before recommending gemstones, Bija mantras, and charity.
- **Cosmic Sage AI Consultation:** Scrollable, per-chart AI assistant with persistent Q&A history, multilingual support, and voice input/audio playback.
- **Prashna, Muhurta & Compatibility:** Live Horary **Prashna Kundli**, **7-Day Muhurta Finder**, **36-Point Ashtakoota Gun Milan**, and downloadable **AI PDF Horoscope Reports**.

## 📸 Screenshots

### Home & Live Panchanga Bento
![Home](Screenshots/home.png)

### Cosmic Sage AI Consultation
![AI Sage](Screenshots/AI.png)

### Ashtakoota Kundali Matching
![Compatibility](Screenshots/compatibility.png)

## 🚀 Quick Start (Docker)
\\\ash
cp .env.example .env
# Add your GEMINI_API_KEY inside .env
docker compose up -d --build
\\\
Open **\http://localhost:8000\** in your browser.

## 📄 License
Licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
