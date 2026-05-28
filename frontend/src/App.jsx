import { useState, useEffect, useRef } from 'react'
import ResearchFeed from './components/ResearchFeed'
import StatsBar from './components/StatsBar'
import StrategyDetail from './components/StrategyDetail'
import FilterBar from './components/FilterBar'
import StatusIndicator from './components/StatusIndicator'
import './App.css'

const WS_URL  = 'ws://localhost:8000/ws/feed'
const API_URL = 'http://localhost:8000/api'

function App() {
  const [cards, setCards]           = useState([])
  const [total, setTotal]           = useState(0)
  const [stats, setStats]           = useState(null)
  const [status, setStatus]         = useState(null)
  const [selected, setSelected]     = useState(null)
  const [page, setPage]             = useState(1)
  const [liveUpdates, setLiveUpdates] = useState([])
  const [filters, setFilters]       = useState({
    strategy_type: '',
    source_type:   '',
    min_score:     0,
    starred_only:  false,
    search:        '',
  })
  const wsRef = useRef(null)

  // WebSocket — live push from backend
  useEffect(() => {
    const connect = () => {
      const ws = new WebSocket(WS_URL)
      ws.onmessage = (e) => {
        const data = JSON.parse(e.data)
        if (data.type === 'new_card') {
          setLiveUpdates(prev => [data.card, ...prev].slice(0, 5))
          fetchCards()
        }
      }
      ws.onclose = () => setTimeout(connect, 3000)
      wsRef.current = ws
    }
    connect()
    return () => wsRef.current?.close()
  }, [])

  // Fetch cards when filters/page change
  const fetchCards = async () => {
    const params = new URLSearchParams({
      page,
      page_size: 20,
      ...Object.fromEntries(
        Object.entries(filters).filter(([_, v]) => v !== '' && v !== false && v !== 0)
      ),
    })
    const res  = await fetch(`${API_URL}/cards?${params}`)
    const data = await res.json()
    setCards(data.cards)
    setTotal(data.total)
  }

  const fetchStats = async () => {
    const [statsRes, statusRes] = await Promise.all([
      fetch(`${API_URL}/stats`),
      fetch(`${API_URL}/status`),
    ])
    setStats(await statsRes.json())
    setStatus(await statusRes.json())
  }

  useEffect(() => { fetchCards() }, [page, filters])
  useEffect(() => {
    fetchStats()
    const interval = setInterval(fetchStats, 30000)
    return () => clearInterval(interval)
  }, [])

  const handleStar = async (id) => {
    await fetch(`${API_URL}/cards/${id}/star`, { method: 'PATCH' })
    fetchCards()
  }

  const triggerRun = async () => {
    await fetch(`${API_URL}/pipeline/run`, { method: 'POST' })
    fetchStats()
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <h1>🤖 AlgoResearch</h1>
          <span className="subtitle">Passive Strategy Discovery Agent</span>
        </div>
        <div className="header-right">
          <StatusIndicator status={status} onTrigger={triggerRun} />
        </div>
      </header>

      {stats && <StatsBar stats={stats} status={status} />}

      {liveUpdates.length > 0 && (
        <div className="live-banner">
          🔔 New cards: {liveUpdates.map(c => (
            <button
              key={c.id}
              className="live-card-pill"
              onClick={() => setSelected(c)}
            >
              {c.title.slice(0, 40)}…
            </button>
          ))}
        </div>
      )}

      <div className="main-layout">
        <aside className="sidebar">
          <FilterBar
            filters={filters}
            stats={stats}
            onChange={f => { setFilters(f); setPage(1) }}
          />
        </aside>

        <main className="content">
          <ResearchFeed
            cards={cards}
            total={total}
            page={page}
            onPageChange={setPage}
            onSelect={setSelected}
            onStar={handleStar}
          />
        </main>

        {selected && (
          <aside className="detail-panel">
            <StrategyDetail
              card={selected}
              onClose={() => setSelected(null)}
              onStar={() => handleStar(selected.id)}
            />
          </aside>
        )}
      </div>
    </div>
  )
}

export default App
