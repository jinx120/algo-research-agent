"""
Reddit scraper using PRAW.
Targets r/algotrading and related subs, filtering for strategy discussions.
"""
import re
import praw
from typing import List
from config import (
    REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET,
    REDDIT_USER_AGENT, REDDIT_SUBREDDITS
)
from db.models import RawItem

# Keywords that suggest a post discusses an actual strategy or method
STRATEGY_SIGNALS = [
    "strategy", "algorithm", "backtest", "sharpe", "returns", "signal",
    "momentum", "mean reversion", "machine learning", "neural", "LSTM",
    "factor", "alpha", "model", "trading system", "live trading",
    "profitable", "paper trading", "automation", "bot", "indicators",
    "regime", "volatility", "portfolio", "arb", "arbitrage",
    "reinforcement", "prediction", "forecast", "ML", "AI", "quant",
    "Kronos", "systematic", "rules-based", "entry", "exit", "edge",
]

NOISE_KEYWORDS = [
    "help me", "can someone", "beginner", "which broker", "tax",
    "paper money", "just started", "new to", "subscription", "fee",
]

def _score_post(title: str, body: str) -> float:
    """Simple heuristic score 0-1 before LLM processing."""
    text = (title + " " + body).lower()
    signal_hits = sum(1 for kw in STRATEGY_SIGNALS if kw.lower() in text)
    noise_hits  = sum(1 for kw in NOISE_KEYWORDS  if kw.lower() in text)
    # Boost posts that mention specific results
    has_numbers = len(re.findall(r'\d+\.?\d*%', text)) > 0
    score = (signal_hits * 0.08) - (noise_hits * 0.15) + (0.2 if has_numbers else 0)
    return min(max(score, 0.0), 1.0)

def _build_reddit() -> praw.Reddit:
    return praw.Reddit(
        client_id=REDDIT_CLIENT_ID,
        client_secret=REDDIT_CLIENT_SECRET,
        user_agent=REDDIT_USER_AGENT,
        read_only=True,
    )

def scrape_reddit(
    subreddits: List[str] = None,
    limit: int = 50,
    min_upvotes: int = 10,
    min_pre_score: float = 0.25,
) -> List[RawItem]:
    """
    Scrape recent/hot posts from algo trading subreddits.
    Returns only items that pass the pre-filter score.
    """
    if not REDDIT_CLIENT_ID or not REDDIT_CLIENT_SECRET:
        print("[Reddit] No credentials set — skipping Reddit scrape")
        return []

    subreddits = subreddits or REDDIT_SUBREDDITS
    reddit = _build_reddit()
    items: List[RawItem] = []

    for sub_name in subreddits:
        print(f"[Reddit] Scraping r/{sub_name} ...")
        try:
            sub = reddit.subreddit(sub_name)
            # Pull from both 'hot' and 'top (week)' to maximize coverage
            posts = list(sub.hot(limit=limit)) + list(sub.top("week", limit=limit // 2))
            seen_ids = set()

            for post in posts:
                if post.id in seen_ids:
                    continue
                seen_ids.add(post.id)

                if post.score < min_upvotes:
                    continue

                body = post.selftext or ""
                # Also pull top comments for context (first 3)
                post.comments.replace_more(limit=0)
                top_comments = " | ".join(
                    c.body[:300]
                    for c in list(post.comments)[:3]
                    if hasattr(c, "body") and len(c.body) > 50
                )
                full_text = f"{body}\n\nTop comments: {top_comments}"

                pre_score = _score_post(post.title, full_text)
                if pre_score < min_pre_score:
                    continue

                items.append(RawItem(
                    source_type="reddit",
                    source_url=f"https://reddit.com{post.permalink}",
                    title=post.title,
                    body=full_text[:4000],  # cap to keep LLM prompt reasonable
                    source_meta={
                        "subreddit": sub_name,
                        "upvotes": post.score,
                        "comments": post.num_comments,
                        "author": str(post.author),
                        "pre_score": round(pre_score, 3),
                        "flair": post.link_flair_text,
                    }
                ))

        except Exception as e:
            print(f"[Reddit] Error scraping r/{sub_name}: {e}")

    print(f"[Reddit] Found {len(items)} candidate posts after pre-filter")
    return items
