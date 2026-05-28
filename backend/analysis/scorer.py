"""
Scoring and deduplication layer.
Computes total_score and novelty for a StrategyCard before saving to DB.
"""
from typing import List
from db.models import StrategyCard
from db.database import search_similar_cards, get_db

# ── Weight table for total_score ─────────────────────────────────────────────
WEIGHTS = {
    "llm_confidence":  0.35,  # how confident the LLM was in its extraction
    "source_quality":  0.25,  # quality of the source
    "has_results":     0.20,  # mentions actual backtest/live results
    "novelty":         0.20,  # how different from existing cards
}

SOURCE_QUALITY = {
    "arxiv":  1.0,
    "web":    0.75,
    "reddit": 0.60,
}

def _source_quality_score(card: StrategyCard) -> float:
    base = SOURCE_QUALITY.get(card.source_type, 0.5)
    # Reddit boost: high-upvote posts with backtest evidence
    if card.source_type == "reddit":
        upvotes = card.source_meta.get("upvotes", 0)
        if upvotes > 500:
            base += 0.15
        elif upvotes > 100:
            base += 0.08
    return min(base, 1.0)


def _has_results_score(card: StrategyCard) -> float:
    """Does the card mention specific quantitative results?"""
    key_results = card.source_meta.get("key_results", "").lower()
    hypothesis  = card.hypothesis.lower()
    combined    = key_results + " " + hypothesis

    result_indicators = [
        "sharpe", "return", "cagr", "drawdown", "win rate",
        "accuracy", "profitable", "annualized", "backtest",
        "live trading", "%", "alpha", "beta",
    ]
    hits = sum(1 for r in result_indicators if r in combined)
    return min(hits * 0.15, 1.0)


def _compute_novelty(card: StrategyCard) -> float:
    """
    Compare this card against existing cards via ChromaDB similarity search.
    Novelty = 1 - max_similarity_to_existing
    Falls back to 0.7 (assume novel) if ChromaDB is unavailable.
    """
    try:
        results = search_similar_cards(card.hypothesis, n_results=5)
        if not results or not results.get("distances"):
            return 0.7
        distances = results["distances"][0]   # cosine distances
        if not distances:
            return 0.7
        max_similarity = 1 - min(distances)   # cosine: 0=identical, 1=opposite
        return round(1 - max_similarity, 3)
    except Exception as e:
        print(f"[Scorer] Novelty computation failed: {e}")
        return 0.7


def _check_duplicate_in_db(card_id: str) -> bool:
    """Return True if this card ID already exists in SQLite."""
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM strategy_cards WHERE id = ?", (card_id,)
    ).fetchone()
    conn.close()
    return row is not None


def score_card(card: StrategyCard) -> StrategyCard:
    """
    Compute novelty and total_score, return updated card.
    """
    llm_conf    = card.confidence
    src_quality = _source_quality_score(card)
    has_results = _has_results_score(card)
    novelty     = _compute_novelty(card)

    total = (
        WEIGHTS["llm_confidence"] * llm_conf +
        WEIGHTS["source_quality"] * src_quality +
        WEIGHTS["has_results"]    * has_results +
        WEIGHTS["novelty"]        * novelty
    )

    card.novelty     = round(novelty, 3)
    card.total_score = round(total, 3)
    return card


def filter_and_score_cards(cards: List[StrategyCard]) -> List[StrategyCard]:
    """
    Deduplicate and score a batch of cards.
    Returns list sorted by total_score descending.
    """
    unique = []
    for card in cards:
        if _check_duplicate_in_db(card.id):
            print(f"[Scorer] Skipping duplicate: {card.id}")
            continue
        card = score_card(card)
        unique.append(card)

    unique.sort(key=lambda c: c.total_score, reverse=True)
    return unique
