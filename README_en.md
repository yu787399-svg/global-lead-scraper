# Global Lead Scraper

[中文](README.md) | **English**

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Playwright-Chromium-2EAD33?logo=playwright&logoColor=white" alt="Playwright">
  <img src="https://img.shields.io/badge/Output-CSV%20%7C%20Excel-217346?logo=microsoftexcel&logoColor=white" alt="CSV">
</p>

> A Playwright-powered crawler that collects business leads from Google Maps by **country × city × industry keyword**:
> company name, phone, email, website, address and rating. Results are written to CSV incrementally,
> with resume support and multi-process sharding — built for export sales prospecting and market research.

<p align="center">
  <a href="https://yu787399-svg.github.io/tuoke-platform/">
    <img src="https://img.shields.io/badge/🚀_Outreach_Platform_Website-WhatsApp_/_TG_/_IG_Automation-ff6b35?style=for-the-badge" alt="Outreach Platform Website">
  </a>
  &nbsp;
  <a href="https://github.com/yu787399-svg/tuoke-platform/releases/latest">
    <img src="https://img.shields.io/badge/⬇️_Direct_Download-2ea44f?style=for-the-badge" alt="Direct Download">
  </a>
</p>

---

## 📊 Pipeline

![pipeline](docs/workflow.svg)

---

## 📌 What it does

- **Input**: countries + cities + industry keywords (electric bike / e-motorcycle keyword sets included by default, replace with any industry)
- **Process**: open Google Maps search → scroll the feed → extract business cards → open detail pages for phone / email / website
- **Output**: per-country CSV / JSON / Excel files, ready to import into a CRM or WhatsApp / Telegram outreach tools

> ⚠️ For **publicly available business information** only. Respect the target platform's terms of service and local laws, throttle your requests, and never use the data for harassment or illegal purposes.

---

## 🧰 Requirements

| Dependency | Version | Notes |
| --- | --- | --- |
| Python | 3.9+ | 3.10 / 3.11 recommended |
| Playwright | latest | browser automation engine |
| Chromium | installed by Playwright | no need for Chrome |
| Optional | pandas, openpyxl | Excel export / table merging |

```bash
pip install -r requirements.txt
python -m playwright install chromium   # one-time browser install
```

---

## 🚀 Quick start (3 steps)

### 1. Configure

Open the latest collector `_crawler_v9.py` and set your output directory:

```python
BASE = r"D:\your\output\dir"
```

Keywords and country/city lists:

- Keywords: the search-term list (e.g. `electric bike shop`, `ebike dealer`)
- Countries: the `COUNTRIES` dict in `global_countries.py` (100+ countries with major cities)

### 2. Build the task queue

```bash
python _build_global_queue.py
```

This creates `_global_queue.json` (country × city × keyword tasks) in your output directory.

### 3. Start crawling

```bash
python _crawler_v9.py
```

Parallel sharding with 4 processes:

```bash
python _crawler_v9.py --slice 0 --total 4
python _crawler_v9.py --slice 1 --total 4
python _crawler_v9.py --slice 2 --total 4
python _crawler_v9.py --slice 3 --total 4
```

Every record is appended to the country CSV immediately; re-running resumes and skips what has already been collected.

---

## 🧾 Output sample

`examples/sample_output.csv` (synthetic sample data, not real customers):

| country | city | company | phone | email | website | rating |
| --- | --- | --- | --- | --- | --- | --- |
| Germany | Berlin | Sample E-Bike GmbH | +49-30-1234567 | info@example-ebike.de | example-ebike.de | 4.6 |
| France | Lyon | Sample Vélo Électrique SARL | +33-4-12345678 | hello@example-velo.fr | example-velo.fr | 4.7 |
| Brazil | São Paulo | Sample Bikes Ltda | +55-11-1234-5678 | contato@example-bikes.com.br | example-bikes.com.br | 4.5 |
| Russia | Moscow | Sample ElectroMoto LLC | +7-495-123-45-67 | sales@example-moto.ru | example-moto.ru | 4.3 |

Full field list:

| Field | Description |
| --- | --- |
| country / city | country / city |
| company | business name |
| phone | phone number (not always public) |
| email | email extracted from website / detail page |
| website | official website |
| category | industry category |
| address | street address |
| rating / reviews | rating / review count |
| image_url | storefront image |
| source | data source (google_maps, ...) |
| first_seen | first collected timestamp |

---

## 📁 Script map

| Script | Purpose |
| --- | --- |
| `_build_global_queue.py` | Build the global task queue (country × city × keyword) |
| `_crawler_v9.py` | **Latest collector**: async Playwright, multi-process, scroll loading, incremental CSV, resume |
| `_crawler_v4.py` ~ `_crawler_v8.py` | Earlier iterations kept for reference |
| `global_countries.py` | Country / city / language mapping table |
| `country_collector.py` | Normalize results into per-country CSVs |
| `global_deep_collector.py` | Deep-scroll batch extraction (one CSV per city) |
| `parse_all_gmaps.py` | Parse raw Maps text into structured company / address records |
| `deep_extract.js` / `extract_v2.js` | In-page JS extraction logic |
| `keyword_builder.py` | Generate keyword sets per industry |
| `check_*.py` | Data integrity / dedup / progress utilities |

---

## ⚙️ Tips

**Change industry** — replace the keyword list (e.g. `solar panel distributor`, `lithium battery supplier`); country data stays the same.

**Avoid bans** — UA rotation, randomized delays and webdriver masking are built in. For large runs use residential proxies (`USE_PROXY = 'http://user:pass@host:port'`) and keep concurrency around 10–30.

**Phones only, no emails** — skipping the website click on detail pages speeds things up 2–3×.

**Cleaning** — dedup, merge and Excel export via `parse_all_gmaps.py`, `build_*` and `_clean_*` scripts.

---

## ❓ FAQ

**Browser not found?** Run `python -m playwright install chromium`; behind a slow network set `PLAYWRIGHT_DOWNLOAD_HOST` to a mirror.

**No new data after a while?** Google Maps rate-limits per IP — lower concurrency, add delays, or rotate proxies.

**Excel shows garbled Chinese?** Output is `utf-8-sig`; if needed open via "Data → From Text" and pick UTF-8.

**Other languages?** Yes — each country in `global_countries.py` has a `lang` field that localizes search results.

---

## 🎁 From leads to conversations

Scraping is only step one. Turning those leads into orders takes outreach and fast replies.
The tool I use alongside this crawler is **Outreach Platform**, which automates the whole loop: find → greet → AI reply → follow up.

<p align="center">
  <a href="https://yu787399-svg.github.io/tuoke-platform/">
    <img src="https://img.shields.io/badge/🎁_Sign_up_free-3_day_trial-2ea44f?style=for-the-badge" alt="Visit Outreach Platform">
  </a>
</p>

- **Multi-platform automation**: WhatsApp / Telegram / Instagram / LinkedIn / Facebook
- **24/7 AI reception**: auto-reply, quote and send catalogs while you sleep
- **Customer whitelist**: protect paid customers from all automated outreach
- **Customer management / bulk sending / data export / product management**
- **Runs on**: Windows 10/11, portable, no installation

> Official site: <https://yu787399-svg.github.io/tuoke-platform/>
> Direct download: <https://github.com/yu787399-svg/tuoke-platform/releases/latest>
> Support / customization: WeChat **787399052**

---

## ⚖️ Disclaimer

This project is for technical learning and lawful market research only. You are responsible for:

1. Complying with target platform terms and robots policies;
2. Complying with local data-protection laws (e.g. GDPR);
3. Never using collected data for harassment, spam or fraud.

The authors assume no liability for misuse.

---

<p align="center">
  <sub>If this project helps you, please consider giving it a ⭐ Star.</sub>
</p>
