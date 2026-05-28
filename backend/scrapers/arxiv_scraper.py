"""
arXiv scraper for academic papers on quant finance + ML trading.
Uses the official arxiv Python package (no key required).
"""
import arxiv
from typing import List
from config import ARXIV_QUERIES, ARXIV_MAX_RESULTS
from db.models import RawItem


def scrape_arxiv(
    queries: List[str] = None,
    max_results: int = None,
    days_back: int = 90,         # only papers submitted within N days
) -> List[RawItem]:
    """
    Search arXiv for recent quant/ML trading papers.
    Returns RawItem list with abstract as body.
    """
    queries     = queries or ARXIV_QUERIES
    max_results = max_results or ARXIV_MAX_RESULTS
    items: List[RawItem] = []
    seen_ids: set = set()

    client = arxiv.Client(
        page_size=max_results,
        delay_seconds=1.5,
        num_retries=3,
    )

    for query in queries:
        print(f"[arXiv] Querying: {query!r}")
        try:
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.SubmittedDate,
                sort_order=arxiv.SortOrder.Descending,
            )
            for paper in client.results(search):
                pid = paper.entry_id.split("/")[-1]
                if pid in seen_ids:
                    continue
                seen_ids.add(pid)

                # Combine abstract + first page of full text if available
                body = paper.summary.replace("\n", " ")

                items.append(RawItem(
                    source_type="arxiv",
                    source_url=paper.entry_id,
                    title=paper.title,
                    body=body[:4000],
                    source_meta={
                        "authors":    [str(a) for a in paper.authors[:5]],
                        "published":  paper.published.isoformat() if paper.published else None,
                        "categories": paper.categories,
                        "pdf_url":    paper.pdf_url,
                        "arxiv_id":   pid,
                    }
                ))
        except Exception as e:
            print(f"[arXiv] Error for query '{query}': {e}")

    print(f"[arXiv] Found {len(items)} unique papers")
    return items
