"""
Central configuration — loaded from .env via python-dotenv
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Ollama ──────────────────────────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "llama3.2")   # or "mistral", "deepseek-r1"

# ── Reddit (PRAW) ────────────────────────────────────────────────────────────
REDDIT_CLIENT_ID     = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT    = os.getenv("REDDIT_USER_AGENT", "algo-research-agent/1.0")
REDDIT_SUBREDDITS    = ["algotrading", "quant", "SecurityAnalysis", "MachineLearning"]

# ── Notifications ────────────────────────────────────────────────────────────
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

# Google Voice SMS via email gateway
GV_SMTP_HOST     = os.getenv("GV_SMTP_HOST", "smtp.gmail.com")
GV_SMTP_PORT     = int(os.getenv("GV_SMTP_PORT", "587"))
GV_SENDER_EMAIL  = os.getenv("GV_SENDER_EMAIL", "")       # your Gmail
GV_SENDER_PASS   = os.getenv("GV_SENDER_PASS", "")        # Gmail App Password
GV_PHONE_NUMBER  = os.getenv("GV_PHONE_NUMBER", "")       # 10-digit, no dashes
# SMS gateway: {number}@txt.voice.google.com

# ── Scheduler ────────────────────────────────────────────────────────────────
SCRAPE_INTERVAL_HOURS = int(os.getenv("SCRAPE_INTERVAL_HOURS", "3"))

# ── Scoring thresholds ───────────────────────────────────────────────────────
# Cards scoring >= this get pushed as notifications
NOTIFY_SCORE_THRESHOLD = float(os.getenv("NOTIFY_SCORE_THRESHOLD", "0.70"))
# Cards scoring >= this are saved to DB even without notification
SAVE_SCORE_THRESHOLD   = float(os.getenv("SAVE_SCORE_THRESHOLD", "0.45"))

# ── arXiv ────────────────────────────────────────────────────────────────────
ARXIV_QUERIES = [
    "algorithmic trading machine learning",
    "quantitative finance deep learning",
    "momentum trading neural network",
    "regime detection financial markets",
    "reinforcement learning portfolio optimization",
    "high frequency trading prediction",
    "factor model equity returns",
]
ARXIV_MAX_RESULTS = 10  # per query per run

# ── Database ─────────────────────────────────────────────────────────────────
DB_PATH         = os.getenv("DB_PATH", "./data/research.db")
CHROMA_PATH     = os.getenv("CHROMA_PATH", "./data/chroma")

# ── API ──────────────────────────────────────────────────────────────────────
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
