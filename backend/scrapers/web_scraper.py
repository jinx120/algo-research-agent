"""
General web scraper for quant finance blogs, QuantConnect forums,
Quantopian archives, and targeted searches for papers like Kronos.
Uses requests + BeautifulSoup (no Selenium needed for these sources).
"""
import re
import requests
from bs4 import BeautifulSoup
from typing import List
from db.models import RawItem

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}

# Static target pages to periodically re-check
TARGET_PAGES = [
    # QuantConnect community — sorted by most liked strategy discussions
    "https://www.quantconnect.com/forum/discussions/1/popular",
    # Quantpedia — free strategy research database
    "https://quantpedia.com/strategies/",
    # Systematic Investor blog
    "https://systematicinvestor.wordpress.com/",
    # AAA Quant strategy archive
    "https://www.aaaquant.com/",
]

# Targeted search queries to look for specific papers/methods
GOOGLE_DORKS = [
    'site:arxiv.org "Kronos" trading algorithm',
    '"Kronos" quantitative trading system filetype:pdf',
    'site:papers.ssrn.com algorithmic trading machine learning 2024',
    '"walk-forward optimization" algo trading success',
    '"live trading" "sharpe ratio" algorithmic system results',
]


def _fetch_page(url: str, timeout: int = 10) -> str:
    """Fetch a URL and return cleaned text."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        # Remove nav, footer, ads
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)[:6000]
    except Exception as e:
        print(f"[WebScraper] Failed to fetch {url}: {e}")
        return ""


def scrape_quantpedia() -> List[RawItem]:
    """Scrape Quantpedia's free strategy listings."""
    items = []
    url = "https://quantpedia.com/strategies/"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        # Each strategy is an <a> in the strategy table
        for link in soup.select("table.wp-block-table a")[:30]:
            href  = link.get("href", "")
            title = link.get_text(strip=True)
            if not title or not href:
                continue
            if not href.startswith("http"):
                href = "https://quantpedia.com" + href
            body = _fetch_page(href)
            if len(body) < 100:
                continue
            items.append(RawItem(
                source_type="web",
                source_url=href,
                title=title,
                body=body,
                source_meta={"source": "quantpedia"}
            ))
    except Exception as e:
        print(f"[WebScraper] Quantpedia error: {e}")
    return items


def scrape_static_pages() -> List[RawItem]:
    """Periodically check known quant blogs/forums for new content."""
    items = []
    for url in TARGET_PAGES:
        text = _fetch_page(url)
        if len(text) < 200:
            continue
        items.append(RawItem(
            source_type="web",
            source_url=url,
            title=f"Page snapshot: {url}",
            body=text,
            source_meta={"source": "static_page"}
        ))
    return items


def search_for_kronos_and_papers() -> List[RawItem]:
    """
    Direct targeted fetch for specific well-known papers / methods.
    Extend this list as you discover more resources.
    """
    TARGETS = [
        # Kronos-style: if you find the exact arXiv or PDF link, add it here
        # Placeholder — the research agent will find the exact link via arXiv
        {
            "url": "https://arxiv.org/search/?query=Kronos+trading&searchtype=all",
            "title": "arXiv search: Kronos trading system",
        },
        {
            "url": "https://arxiv.org/search/?query=autonomous+trading+system+ML&searchtype=all&start=0",
            "title": "arXiv: autonomous trading ML systems",
        },
        {
            "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3247865",
            "title": "SSRN: Machine Learning for Asset Managers",
        },
    ]
    items = []
    for t in TARGETS:
        body = _fetch_page(t["url"])
        if len(body) > 100:
            items.append(RawItem(
                source_type="web",
                source_url=t["url"],
                title=t["title"],
                body=body,
                source_meta={"source": "targeted_search"}
            ))
    return items


def scrape_web() -> List[RawItem]:
    """Run all web scrapers and return combined items."""
    items = []
    print("[WebScraper] Fetching targeted papers ...")
    items += search_for_kronos_and_papers()
    print("[WebScraper] Fetching Quantpedia strategies ...")
    items += scrape_quantpedia()
    print(f"[WebScraper] Total web items: {len(items)}")
    return items
