"""
LLM pipeline using Ollama (local model).
Takes a RawItem and returns a partially-filled StrategyCard.
"""
import json
import hashlib
import requests
from typing import Optional
from config import OLLAMA_BASE_URL, OLLAMA_MODEL
from db.models import RawItem, StrategyCard

OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_CHAT_URL     = f"{OLLAMA_BASE_URL}/api/chat"

# ── Prompts ───────────────────────────────────────────────────────────────────

RELEVANCE_PROMPT = """You are a quantitative finance research assistant.

Read the following text and decide if it describes a concrete algorithmic trading
strategy, method, or system that could be replicated or studied.

Respond with ONLY a JSON object:
{{
  "is_relevant": true/false,
  "reason": "one sentence"
}}

Text:
---
{text}
---
"""

EXTRACTION_PROMPT = """You are a quantitative finance research assistant extracting
structured information from a research discussion or paper.

Extract a strategy hypothesis card from the following text.

Respond with ONLY a valid JSON object matching this exact schema:
{{
  "hypothesis": "A clear 2-3 sentence description of the core trading idea",
  "strategy_type": "one of: momentum | mean_reversion | ml_prediction | arbitrage | options | macro | pairs_trading | market_making | other",
  "signals": ["list", "of", "specific", "signals", "or", "indicators", "used"],
  "timeframe": "one of: tick | intraday | daily | weekly | monthly | unknown",
  "asset_class": "one of: equity | crypto | forex | futures | multi | unknown",
  "confidence": 0.0_to_1.0_float,
  "key_results": "any mentioned backtest/live results (Sharpe, returns, etc.)",
  "tags": ["relevant", "keyword", "tags"],
  "novelty_notes": "what makes this different or interesting"
}}

If a field cannot be determined, use "unknown" for strings or 0.5 for confidence.

Text:
---
{text}
---
"""

# ── Ollama calls ──────────────────────────────────────────────────────────────

def _call_ollama(prompt: str, model: str = None, temperature: float = 0.1) -> str:
    """Call Ollama generate endpoint and return raw text response."""
    model = model or OLLAMA_MODEL
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": 1024,
        }
    }
    try:
        r = requests.post(OLLAMA_GENERATE_URL, json=payload, timeout=120)
        r.raise_for_status()
        return r.json().get("response", "")
    except requests.ConnectionError:
        print(f"[LLM] Cannot connect to Ollama at {OLLAMA_BASE_URL}. Is it running?")
        return ""
    except Exception as e:
        print(f"[LLM] Ollama error: {e}")
        return ""


def _extract_json(text: str) -> Optional[dict]:
    """Extract first valid JSON object from LLM response."""
    # Find JSON block (handles markdown code fences)
    text = text.strip()
    for marker in ["```json", "```"]:
        if marker in text:
            text = text.split(marker)[1].split("```")[0].strip()
            break
    # Find first { ... }
    start = text.find("{")
    end   = text.rfind("}") + 1
    if start == -1 or end == 0:
        return None
    try:
        return json.loads(text[start:end])
    except json.JSONDecodeError as e:
        print(f"[LLM] JSON parse error: {e}")
        return None


def check_relevance(item: RawItem) -> tuple[bool, str]:
    """Quick relevance check — fast, binary decision."""
    prompt = RELEVANCE_PROMPT.format(
        text=f"Title: {item.title}\n\n{item.body[:2000]}"
    )
    response = _call_ollama(prompt, temperature=0.0)
    if not response:
        return False, "LLM unavailable"
    result = _extract_json(response)
    if not result:
        # Fallback: look for "true" in response
        return "true" in response.lower(), "parse failed"
    return result.get("is_relevant", False), result.get("reason", "")


def extract_strategy_card(item: RawItem) -> Optional[StrategyCard]:
    """
    Full extraction pipeline.
    1. Check relevance
    2. Extract structured card
    3. Build StrategyCard object
    """
    print(f"[LLM] Processing: {item.title[:60]}...")

    # Step 1: relevance gate
    is_relevant, reason = check_relevance(item)
    if not is_relevant:
        print(f"[LLM]   → Not relevant: {reason}")
        return None

    # Step 2: extract structured data
    prompt = EXTRACTION_PROMPT.format(
        text=f"Title: {item.title}\n\nSource: {item.source_url}\n\n{item.body[:3500]}"
    )
    response = _call_ollama(prompt, temperature=0.15)
    if not response:
        return None

    data = _extract_json(response)
    if not data:
        print(f"[LLM]   → Could not parse JSON response")
        return None

    # Step 3: build card
    card_id = hashlib.sha256(
        f"{item.source_url}{item.title}".encode()
    ).hexdigest()[:16]

    card = StrategyCard(
        id            = card_id,
        source_type   = item.source_type,
        source_url    = item.source_url,
        title         = item.title,
        raw_summary   = item.body[:500],
        hypothesis    = data.get("hypothesis", "Not extracted"),
        strategy_type = data.get("strategy_type", "other"),
        signals       = data.get("signals", []),
        timeframe     = data.get("timeframe", "unknown"),
        asset_class   = data.get("asset_class", "unknown"),
        confidence    = float(data.get("confidence", 0.5)),
        novelty       = 0.5,  # will be updated by scorer
        total_score   = 0.0,  # will be computed by scorer
        tags          = data.get("tags", []),
        source_meta   = {
            **item.source_meta,
            "key_results":   data.get("key_results", ""),
            "novelty_notes": data.get("novelty_notes", ""),
        }
    )

    print(f"[LLM]   → Card created: type={card.strategy_type}, confidence={card.confidence:.2f}")
    return card


def check_ollama_health() -> bool:
    """Return True if Ollama is running and the configured model is available."""
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        models = [m["name"] for m in r.json().get("models", [])]
        available = any(OLLAMA_MODEL in m for m in models)
        if not available:
            print(f"[LLM] Warning: model '{OLLAMA_MODEL}' not found. Available: {models}")
        return True
    except Exception:
        return False
