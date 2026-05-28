# 🤖 AlgoResearch Agent

Passive research agent that monitors r/algotrading, arXiv, and quant finance sites,
uses a local LLM (Ollama) to extract strategy hypotheses, scores them for novelty and
quality, and pings you via Discord and/or Google Voice SMS when something worth
investigating is found.

---

## ⚡ Quick Start

### 1. Install Ollama + pull a model

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model (pick one):
ollama pull llama3.2        # 2GB — recommended starting point
ollama pull mistral         # 4GB — better reasoning
ollama pull deepseek-r1     # best reasoning, 4.7GB

# Start Ollama (if not already running as a service)
ollama serve
```

### 2. Set up Python backend

```bash
cd algo-research-agent/backend

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy and fill in your config
cp ../.env.example ../.env
nano ../.env   # fill in Reddit creds, Discord webhook, Google Voice
```

### 3. Set up Reddit API credentials (free)

1. Go to https://www.reddit.com/prefs/apps
2. Click **"Create Another App"** → select **"script"**
3. Name it anything (e.g. "algo-research")
4. Redirect URI: `http://localhost:8080`
5. Copy the **client_id** (under your app name) and **secret**
6. Paste into `.env`

### 4. Set up Discord webhook (optional but recommended)

1. Open your Discord server → any channel → **Edit Channel**
2. **Integrations** → **Webhooks** → **New Webhook**
3. Copy the webhook URL → paste into `.env` as `DISCORD_WEBHOOK_URL`

### 5. Set up Google Voice SMS (optional)

1. Go to myaccount.google.com → Security → 2-Step Verification → **App passwords**
2. Generate a password for "Mail" / "Other"
3. Fill `GV_SENDER_EMAIL`, `GV_SENDER_PASS`, `GV_PHONE_NUMBER` in `.env`

### 6. Start the backend

```bash
cd backend
source .venv/bin/activate
python main.py
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### 7. Start the React frontend

```bash
cd frontend
npm install
npm run dev
# Dashboard at http://localhost:3000
```

---

## 🏗️ Architecture

```
Scrapers (Reddit PRAW + arXiv + Web)
    ↓
Pre-filter (keyword scoring)
    ↓
Ollama LLM (relevance check → structured extraction)
    ↓
Scorer (confidence × source quality × results evidence × novelty)
    ↓
SQLite + ChromaDB (persistence + vector similarity)
    ↓
Notifications (Discord webhook + Google Voice SMS)
    ↓
React Dashboard (live WebSocket feed)
```

---

## 📁 Project Structure

```
backend/
  main.py              — FastAPI app + scheduler
  pipeline.py          — Main orchestrator
  config.py            — All settings (env vars)
  scrapers/
    reddit_scraper.py  — PRAW Reddit scraper
    arxiv_scraper.py   — arXiv paper fetcher
    web_scraper.py     — Quantpedia + targeted pages
  analysis/
    llm_analyzer.py    — Ollama LLM pipeline
    scorer.py          — Scoring + deduplication
  notifications/
    discord_notifier.py
    sms_notifier.py    — Google Voice via email
  db/
    database.py        — SQLite + ChromaDB
    models.py          — Data models

frontend/src/
  App.jsx              — Root component
  components/
    ResearchFeed.jsx   — Card grid
    StrategyCard.jsx   — Individual card
    StrategyDetail.jsx — Side panel detail view
    FilterBar.jsx      — Left sidebar filters
    StatsBar.jsx       — Top stats strip
    StatusIndicator.jsx— Pipeline status + trigger
```

---

## 🔧 Adding the ScrapeMCP Playwright Scraper

Since you have ScrapeMCP with Playwright installed, the `web_scraper.py` can be
upgraded to use it for JS-rendered pages. See: `scrapers/web_scraper.py` and
replace `requests.get()` calls with ScrapeMCP tool calls for sites that need
JavaScript execution (e.g. QuantConnect forum, SSRN).

---

## 📊 Scoring System

| Component | Weight | Description |
|-----------|--------|-------------|
| LLM Confidence | 35% | How confident the LLM was in extraction |
| Source Quality | 25% | arXiv=1.0, Web=0.75, Reddit=0.6 (boosted by upvotes) |
| Has Results | 20% | Mentions Sharpe, returns, backtest stats |
| Novelty | 20% | Cosine similarity vs existing cards (ChromaDB) |

Cards ≥ 0.70 → notification (Discord + SMS)
Cards ≥ 0.45 → saved to DB (no notification)

---

## 🔎 Manually triggering a scan

```bash
# Full scan (all sources)
python pipeline.py

# Single source
python pipeline.py reddit
python pipeline.py arxiv
python pipeline.py web
```

Or click **▶ Scan Now** in the dashboard.
