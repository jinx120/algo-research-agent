"""
Pydantic models for API responses and internal data transfer.
"""
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

# ── Internal dataclass (used by scrapers + LLM pipeline) ────────────────────

@dataclass
class RawItem:
    """Raw scraped item before LLM processing."""
    source_type: str              # 'reddit' | 'arxiv' | 'web'
    source_url: str
    title: str
    body: str                     # full text to send to LLM
    source_meta: dict = field(default_factory=dict)  # upvotes, author, etc.


@dataclass
class StrategyCard:
    """Fully processed strategy hypothesis card."""
    id: str
    source_type: str
    source_url: str
    title: str
    raw_summary: str
    hypothesis: str
    strategy_type: str            # momentum|mean_rev|ml|arb|options|macro|other
    signals: List[str] = field(default_factory=list)
    timeframe: str = "unknown"
    asset_class: str = "unknown"
    confidence: float = 0.0
    novelty: float = 0.0
    total_score: float = 0.0
    notified: bool = False
    starred: bool = False
    tags: List[str] = field(default_factory=list)
    source_meta: dict = field(default_factory=dict)
    created_at: Optional[str] = None

    def to_db_row(self):
        return {
            "id": self.id,
            "source_type": self.source_type,
            "source_url": self.source_url,
            "title": self.title,
            "raw_summary": self.raw_summary,
            "hypothesis": self.hypothesis,
            "strategy_type": self.strategy_type,
            "signals": json.dumps(self.signals),
            "timeframe": self.timeframe,
            "asset_class": self.asset_class,
            "confidence": self.confidence,
            "novelty": self.novelty,
            "total_score": self.total_score,
            "notified": int(self.notified),
            "starred": int(self.starred),
            "tags": json.dumps(self.tags),
            "source_meta": json.dumps(self.source_meta),
        }

    @classmethod
    def from_db_row(cls, row) -> "StrategyCard":
        d = dict(row)
        d["signals"]    = json.loads(d.get("signals") or "[]")
        d["tags"]       = json.loads(d.get("tags") or "[]")
        d["source_meta"]= json.loads(d.get("source_meta") or "{}")
        d["notified"]   = bool(d.get("notified", 0))
        d["starred"]    = bool(d.get("starred", 0))
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


# ── Pydantic API response models ─────────────────────────────────────────────

class StrategyCardResponse(BaseModel):
    id: str
    created_at: Optional[str]
    source_type: str
    source_url: Optional[str]
    title: str
    hypothesis: str
    strategy_type: str
    signals: List[str]
    timeframe: str
    asset_class: str
    confidence: float
    novelty: float
    total_score: float
    starred: bool
    tags: List[str]
    source_meta: dict

class CardListResponse(BaseModel):
    total: int
    cards: List[StrategyCardResponse]

class RunStatus(BaseModel):
    status: str          # 'idle' | 'running' | 'error'
    last_run: Optional[str]
    next_run: Optional[str]
    cards_today: int
    total_cards: int
