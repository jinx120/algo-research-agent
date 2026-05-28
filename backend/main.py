"""
FastAPI backend — REST API + WebSocket for the React dashboard.
Scheduler runs the research pipeline on a configurable interval.
"""
import threading
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config import API_HOST, API_PORT, SCRAPE_INTERVAL_HOURS
from db.database import get_db, init_db
from db.models import StrategyCard, StrategyCardResponse, CardListResponse, RunStatus

app = FastAPI(
    title="AlgoResearch Agent API",
    description="Passive research agent for algorithmic trading strategies",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── WebSocket connection manager ─────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []
        self._lock = threading.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        with self._lock:
            self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        with self._lock:
            self.active = [c for c in self.active if c != ws]

    async def broadcast(self, data: dict):
        with self._lock:
            connections = list(self.active)
        for ws in connections:
            try:
                await ws.send_json(data)
            except Exception:
                pass

manager = ConnectionManager()

# ── Scheduler ────────────────────────────────────────────────────────────────
scheduler = BackgroundScheduler(timezone="UTC")
_pipeline_lock = threading.Lock()
_pipeline_status = {
    "status":     "idle",
    "last_run":   None,
    "next_run":   None,
    "last_summary": {},
}

def _run_pipeline_task():
    global _pipeline_status
    if _pipeline_lock.locked():
        print("[Scheduler] Pipeline already running, skipping")
        return
    with _pipeline_lock:
        _pipeline_status["status"] = "running"
        try:
            from pipeline import run_pipeline
            summary = run_pipeline()
            _pipeline_status["status"]       = "idle"
            _pipeline_status["last_run"]     = datetime.utcnow().isoformat()
            _pipeline_status["last_summary"] = summary
        except Exception as e:
            print(f"[Scheduler] Pipeline error: {e}")
            _pipeline_status["status"] = "error"


@app.on_event("startup")
async def startup():
    init_db()
    scheduler.add_job(
        _run_pipeline_task,
        trigger=IntervalTrigger(hours=SCRAPE_INTERVAL_HOURS),
        id="research_pipeline",
        next_run_time=datetime.utcnow() + timedelta(seconds=10),  # first run after 10s
    )
    scheduler.start()
    next_run = scheduler.get_job("research_pipeline").next_run_time
    _pipeline_status["next_run"] = next_run.isoformat() if next_run else None
    print(f"[API] Startup complete. Pipeline scheduled every {SCRAPE_INTERVAL_HOURS}h")


@app.on_event("shutdown")
async def shutdown():
    scheduler.shutdown(wait=False)


# ── REST endpoints ────────────────────────────────────────────────────────────

@app.get("/api/status", response_model=RunStatus)
def get_status():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM strategy_cards").fetchone()[0]
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0).isoformat()
    today = conn.execute(
        "SELECT COUNT(*) FROM strategy_cards WHERE created_at >= ?", (today_start,)
    ).fetchone()[0]
    conn.close()

    job = scheduler.get_job("research_pipeline")
    next_run = job.next_run_time.isoformat() if job and job.next_run_time else None

    return RunStatus(
        status      = _pipeline_status["status"],
        last_run    = _pipeline_status.get("last_run"),
        next_run    = next_run,
        cards_today = today,
        total_cards = total,
    )


@app.get("/api/cards", response_model=CardListResponse)
def list_cards(
    page:          int   = Query(1, ge=1),
    page_size:     int   = Query(20, ge=1, le=100),
    strategy_type: str   = Query(None),
    source_type:   str   = Query(None),
    min_score:     float = Query(0.0),
    starred_only:  bool  = Query(False),
    search:        str   = Query(None),
):
    conn = get_db()
    filters, params = [], []

    if strategy_type:
        filters.append("strategy_type = ?")
        params.append(strategy_type)
    if source_type:
        filters.append("source_type = ?")
        params.append(source_type)
    if min_score > 0:
        filters.append("total_score >= ?")
        params.append(min_score)
    if starred_only:
        filters.append("starred = 1")
    if search:
        filters.append("(title LIKE ? OR hypothesis LIKE ? OR tags LIKE ?)")
        params += [f"%{search}%"] * 3

    where = ("WHERE " + " AND ".join(filters)) if filters else ""
    total = conn.execute(f"SELECT COUNT(*) FROM strategy_cards {where}", params).fetchone()[0]

    offset = (page - 1) * page_size
    rows = conn.execute(
        f"SELECT * FROM strategy_cards {where} ORDER BY total_score DESC LIMIT ? OFFSET ?",
        params + [page_size, offset],
    ).fetchall()
    conn.close()

    cards = [StrategyCard.from_db_row(r) for r in rows]
    response_cards = []
    for c in cards:
        response_cards.append(StrategyCardResponse(
            id=c.id, created_at=c.created_at, source_type=c.source_type,
            source_url=c.source_url, title=c.title, hypothesis=c.hypothesis,
            strategy_type=c.strategy_type, signals=c.signals,
            timeframe=c.timeframe, asset_class=c.asset_class,
            confidence=c.confidence, novelty=c.novelty,
            total_score=c.total_score, starred=c.starred,
            tags=c.tags, source_meta=c.source_meta,
        ))

    return CardListResponse(total=total, cards=response_cards)


@app.get("/api/cards/{card_id}", response_model=StrategyCardResponse)
def get_card(card_id: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM strategy_cards WHERE id = ?", (card_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Card not found")
    c = StrategyCard.from_db_row(row)
    return StrategyCardResponse(
        id=c.id, created_at=c.created_at, source_type=c.source_type,
        source_url=c.source_url, title=c.title, hypothesis=c.hypothesis,
        strategy_type=c.strategy_type, signals=c.signals,
        timeframe=c.timeframe, asset_class=c.asset_class,
        confidence=c.confidence, novelty=c.novelty,
        total_score=c.total_score, starred=c.starred,
        tags=c.tags, source_meta=c.source_meta,
    )


@app.patch("/api/cards/{card_id}/star")
def toggle_star(card_id: str):
    conn = get_db()
    row = conn.execute("SELECT starred FROM strategy_cards WHERE id=?", (card_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Card not found")
    new_val = 0 if row["starred"] else 1
    conn.execute("UPDATE strategy_cards SET starred=? WHERE id=?", (new_val, card_id))
    conn.commit()
    conn.close()
    return {"starred": bool(new_val)}


@app.post("/api/pipeline/run")
def trigger_pipeline(background_tasks: BackgroundTasks):
    """Manually trigger a research pipeline run."""
    if _pipeline_status["status"] == "running":
        raise HTTPException(status_code=409, detail="Pipeline already running")
    background_tasks.add_task(_run_pipeline_task)
    return {"message": "Pipeline run started"}


@app.get("/api/stats")
def get_stats():
    conn = get_db()
    by_type   = conn.execute(
        "SELECT strategy_type, COUNT(*) as n FROM strategy_cards GROUP BY strategy_type ORDER BY n DESC"
    ).fetchall()
    by_source = conn.execute(
        "SELECT source_type, COUNT(*) as n FROM strategy_cards GROUP BY source_type ORDER BY n DESC"
    ).fetchall()
    avg_score = conn.execute("SELECT AVG(total_score) FROM strategy_cards").fetchone()[0]
    conn.close()

    return {
        "by_strategy_type": [dict(r) for r in by_type],
        "by_source":        [dict(r) for r in by_source],
        "avg_score":        round(avg_score or 0, 3),
    }


# ── WebSocket live feed ───────────────────────────────────────────────────────
@app.websocket("/ws/feed")
async def websocket_feed(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; server pushes on new cards
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=False)
