"""
Discord webhook notifier.
Sends rich embeds with strategy card details.
"""
import requests
from datetime import datetime
from config import DISCORD_WEBHOOK_URL
from db.models import StrategyCard

# Color coding by strategy type
TYPE_COLORS = {
    "momentum":        0x3498db,   # blue
    "mean_reversion":  0xe74c3c,   # red
    "ml_prediction":   0x9b59b6,   # purple
    "arbitrage":       0x2ecc71,   # green
    "options":         0xe67e22,   # orange
    "macro":           0x1abc9c,   # teal
    "pairs_trading":   0xf39c12,   # yellow
    "market_making":   0x16a085,   # dark teal
    "other":           0x95a5a6,   # gray
}

SCORE_EMOJI = {
    "high":   "🔥",   # >= 0.80
    "medium": "📊",   # >= 0.60
    "low":    "📌",   # < 0.60
}

def _score_emoji(score: float) -> str:
    if score >= 0.80: return SCORE_EMOJI["high"]
    if score >= 0.60: return SCORE_EMOJI["medium"]
    return SCORE_EMOJI["low"]

def _source_emoji(source_type: str) -> str:
    return {"reddit": "💬", "arxiv": "📄", "web": "🌐"}.get(source_type, "🔍")


def send_discord_card(card: StrategyCard) -> bool:
    """
    Post a strategy card as a Discord embed.
    Returns True on success.
    """
    if not DISCORD_WEBHOOK_URL:
        print("[Discord] No webhook URL configured — skipping")
        return False

    color    = TYPE_COLORS.get(card.strategy_type, TYPE_COLORS["other"])
    emoji    = _score_emoji(card.total_score)
    src_icon = _source_emoji(card.source_type)

    # Build signals string
    signals_str = " · ".join(card.signals[:6]) if card.signals else "Not specified"

    # Key results from meta
    key_results = card.source_meta.get("key_results", "") or "Not reported"

    # Upvotes for Reddit
    upvotes_str = ""
    if card.source_type == "reddit":
        upvotes_str = f"  ↑{card.source_meta.get('upvotes', '?')} upvotes"

    embed = {
        "title": f"{emoji} {card.title[:200]}",
        "url": card.source_url,
        "color": color,
        "description": f"```{card.hypothesis[:400]}```",
        "fields": [
            {
                "name": "📈 Strategy Type",
                "value": card.strategy_type.replace("_", " ").title(),
                "inline": True,
            },
            {
                "name": "⏱️ Timeframe",
                "value": card.timeframe.title(),
                "inline": True,
            },
            {
                "name": "💼 Asset Class",
                "value": card.asset_class.replace("_", " ").title(),
                "inline": True,
            },
            {
                "name": "🎯 Signals Used",
                "value": signals_str[:200],
                "inline": False,
            },
            {
                "name": "📊 Reported Results",
                "value": key_results[:200],
                "inline": False,
            },
            {
                "name": "🏆 Score",
                "value": (
                    f"Total: **{card.total_score:.2f}** | "
                    f"Confidence: **{card.confidence:.2f}** | "
                    f"Novelty: **{card.novelty:.2f}**"
                ),
                "inline": False,
            },
        ],
        "footer": {
            "text": f"{src_icon} {card.source_type.upper()}{upvotes_str}  •  ID: {card.id}"
        },
        "timestamp": datetime.utcnow().isoformat(),
    }

    if card.tags:
        embed["fields"].append({
            "name": "🏷️ Tags",
            "value": " ".join(f"`{t}`" for t in card.tags[:10]),
            "inline": False,
        })

    payload = {
        "username": "AlgoResearch Bot 🤖",
        "embeds": [embed],
    }

    try:
        r = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=10)
        r.raise_for_status()
        print(f"[Discord] Sent card {card.id} successfully")
        return True
    except Exception as e:
        print(f"[Discord] Failed to send: {e}")
        return False


def send_discord_summary(cards_count: int, top_card: StrategyCard = None) -> bool:
    """Send a brief run summary notification."""
    if not DISCORD_WEBHOOK_URL:
        return False

    msg = f"🔄 **Research scan complete** — {cards_count} new strategy cards found"
    if top_card:
        msg += f"\n\n🏆 **Top card:** {top_card.title[:100]}\nScore: {top_card.total_score:.2f}"

    try:
        r = requests.post(
            DISCORD_WEBHOOK_URL,
            json={"username": "AlgoResearch Bot 🤖", "content": msg},
            timeout=10,
        )
        r.raise_for_status()
        return True
    except Exception as e:
        print(f"[Discord] Summary send failed: {e}")
        return False
