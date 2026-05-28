"""
Main research pipeline orchestrator.
Called by the scheduler every N hours.

Flow:
  Scrapers → LLM Analyzer → Scorer → DB save → Notifications
"""
import sys
from datetime import datetime
from typing import List
from config import NOTIFY_SCORE_THRESHOLD, SAVE_SCORE_THRESHOLD

from db.database import get_db, upsert_card_embedding, init_db
from db.models import StrategyCard, RawItem
from analysis.llm_analyzer import extract_strategy_card, check_ollama_health
from analysis.scorer import filter_and_score_cards
from notifications.discord_notifier import send_discord_card, send_discord_summary
from notifications.sms_notifier import send_sms_alert, send_sms_summary

# Lazy imports for scrapers (some may fail if deps missing)
def _import_scrapers():
    scrapers = {}
    try:
        from scrapers.reddit_scraper import scrape_reddit
        scrapers["reddit"] = scrape_reddit
    except ImportError as e:
        print(f"[Pipeline] Reddit scraper unavailable: {e}")

    try:
        from scrapers.arxiv_scraper import scrape_arxiv
        scrapers["arxiv"] = scrape_arxiv
    except ImportError as e:
        print(f"[Pipeline] arXiv scraper unavailable: {e}")

    try:
        from scrapers.web_scraper import scrape_web
        scrapers["web"] = scrape_web
    except ImportError as e:
        print(f"[Pipeline] Web scraper unavailable: {e}")

    return scrapers


def _save_card(card: StrategyCard) -> bool:
    """Persist a card to SQLite and index in ChromaDB."""
    try:
        conn = get_db()
        row  = card.to_db_row()
        cols = ", ".join(row.keys())
        plch = ", ".join(["?"] * len(row))
        conn.execute(
            f"INSERT OR IGNORE INTO strategy_cards ({cols}) VALUES ({plch})",
            list(row.values())
        )
        conn.commit()
        conn.close()

        # Embed in ChromaDB for future novelty scoring
        upsert_card_embedding(
            card_id  = card.id,
            text     = f"{card.title} {card.hypothesis}",
            metadata = {
                "strategy_type": card.strategy_type,
                "total_score":   card.total_score,
                "source_type":   card.source_type,
            }
        )
        return True
    except Exception as e:
        print(f"[Pipeline] DB save error for {card.id}: {e}")
        return False


def _log_run(source: str, items_found: int, cards_saved: int, error: str = None):
    try:
        conn = get_db()
        conn.execute(
            """INSERT INTO scrape_runs (source, items_found, cards_saved, error, finished_at)
               VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)""",
            (source, items_found, cards_saved, error)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[Pipeline] Run log error: {e}")


def run_pipeline(sources: List[str] = None) -> dict:
    """
    Execute full research pipeline.
    Returns summary dict.
    """
    print(f"\n{'='*60}")
    print(f"[Pipeline] Starting research run at {datetime.now().isoformat()}")
    print(f"{'='*60}")

    # Health check
    if not check_ollama_health():
        print("[Pipeline] ⚠️  Ollama not reachable. Start it with: ollama serve")
        print("[Pipeline]    Then pull a model: ollama pull llama3.2")

    init_db()
    scrapers  = _import_scrapers()
    sources   = sources or list(scrapers.keys())

    all_raw: List[RawItem] = []
    for name in sources:
        if name not in scrapers:
            continue
        print(f"\n[Pipeline] Running {name} scraper...")
        try:
            raw = scrapers[name]()
            all_raw.extend(raw)
            print(f"[Pipeline] {name}: {len(raw)} raw items")
        except Exception as e:
            print(f"[Pipeline] {name} scraper failed: {e}")
            _log_run(name, 0, 0, str(e))

    print(f"\n[Pipeline] Total raw items: {len(all_raw)}")
    print(f"[Pipeline] Running LLM analysis...")

    # LLM extraction
    cards: List[StrategyCard] = []
    for raw in all_raw:
        card = extract_strategy_card(raw)
        if card:
            cards.append(card)

    print(f"[Pipeline] LLM produced {len(cards)} cards")

    # Score + deduplicate
    cards = filter_and_score_cards(cards)
    print(f"[Pipeline] After dedup: {len(cards)} unique cards")

    # Save + notify
    saved    = 0
    notified = 0
    top_card = None

    for card in cards:
        if card.total_score < SAVE_SCORE_THRESHOLD:
            continue

        if _save_card(card):
            saved += 1
            if top_card is None or card.total_score > top_card.total_score:
                top_card = card

        # Notifications for high-scoring cards
        if card.total_score >= NOTIFY_SCORE_THRESHOLD and not card.notified:
            print(f"[Pipeline] 🔔 Notifying for card: {card.id} (score={card.total_score:.2f})")
            send_discord_card(card)
            send_sms_alert(card)

            # Mark as notified
            try:
                conn = get_db()
                conn.execute(
                    "UPDATE strategy_cards SET notified=1 WHERE id=?", (card.id,)
                )
                conn.commit()
                conn.close()
                notified += 1
            except Exception as e:
                print(f"[Pipeline] Mark notified error: {e}")

    # Send summary notifications
    if saved > 0:
        send_discord_summary(saved, top_card)
        send_sms_summary(saved)

    summary = {
        "timestamp":   datetime.now().isoformat(),
        "raw_items":   len(all_raw),
        "cards_found": len(cards),
        "cards_saved": saved,
        "notified":    notified,
    }

    print(f"\n[Pipeline] ✅ Run complete: {summary}")
    _log_run("all", len(all_raw), saved)
    return summary


if __name__ == "__main__":
    # Allow running a single source: python pipeline.py reddit
    sources = sys.argv[1:] or None
    run_pipeline(sources)
