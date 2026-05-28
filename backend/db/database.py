"""
SQLite database setup + ChromaDB vector store initialization.
All persistence lives in ./data/
"""
import sqlite3
import os
from pathlib import Path
from config import DB_PATH, CHROMA_PATH

# ── SQLite ───────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS strategy_cards (
    id            TEXT PRIMARY KEY,          -- sha256 of source_url + title
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    source_type   TEXT NOT NULL,             -- 'reddit' | 'arxiv' | 'web'
    source_url    TEXT,
    title         TEXT,
    raw_summary   TEXT,                      -- original text excerpt
    hypothesis    TEXT,                      -- LLM-extracted hypothesis
    strategy_type TEXT,                      -- momentum|mean_rev|ml|arb|options|macro
    signals       TEXT,                      -- JSON array of signals
    timeframe     TEXT,                      -- intraday|daily|weekly|monthly
    asset_class   TEXT,                      -- equity|crypto|forex|futures|multi
    confidence    REAL DEFAULT 0.0,          -- LLM confidence 0-1
    novelty       REAL DEFAULT 0.0,          -- how different from existing cards
    total_score   REAL DEFAULT 0.0,          -- weighted final score
    notified      INTEGER DEFAULT 0,         -- 1 if push notification was sent
    starred       INTEGER DEFAULT 0,         -- user starred in dashboard
    tags          TEXT,                      -- JSON array
    source_meta   TEXT                       -- JSON: upvotes, comments, authors etc.
);

CREATE TABLE IF NOT EXISTS scrape_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    finished_at DATETIME,
    source      TEXT,
    items_found INTEGER DEFAULT 0,
    cards_saved INTEGER DEFAULT 0,
    error       TEXT
);

CREATE INDEX IF NOT EXISTS idx_score ON strategy_cards(total_score DESC);
CREATE INDEX IF NOT EXISTS idx_created ON strategy_cards(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notified ON strategy_cards(notified);
"""

def get_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    print(f"[DB] SQLite initialized at {DB_PATH}")

# ── ChromaDB ─────────────────────────────────────────────────────────────────
_chroma_client = None
_chroma_collection = None

def get_chroma():
    global _chroma_client, _chroma_collection
    if _chroma_collection is not None:
        return _chroma_collection
    try:
        import chromadb
        Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
        _chroma_collection = _chroma_client.get_or_create_collection(
            name="strategy_cards",
            metadata={"hnsw:space": "cosine"}
        )
        print(f"[ChromaDB] Collection ready at {CHROMA_PATH}")
    except ImportError:
        print("[ChromaDB] chromadb not installed — vector search disabled")
        _chroma_collection = None
    return _chroma_collection

def upsert_card_embedding(card_id: str, text: str, metadata: dict):
    """Embed a strategy card's hypothesis text for similarity search."""
    col = get_chroma()
    if col is None:
        return
    try:
        col.upsert(
            ids=[card_id],
            documents=[text],
            metadatas=[metadata]
        )
    except Exception as e:
        print(f"[ChromaDB] upsert error: {e}")

def search_similar_cards(query: str, n_results: int = 5):
    """Find cards semantically similar to a query string."""
    col = get_chroma()
    if col is None:
        return []
    try:
        results = col.query(query_texts=[query], n_results=n_results)
        return results
    except Exception as e:
        print(f"[ChromaDB] search error: {e}")
        return []
