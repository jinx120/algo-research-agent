export default function StatsBar({ stats, status }) {
  if (!stats) return null

  return (
    <div className="stats-bar">
      <div className="stat-item">
        <span className="stat-num">{status?.total_cards ?? '—'}</span>
        <span className="stat-label">Total Cards</span>
      </div>
      <div className="stat-item">
        <span className="stat-num">{status?.cards_today ?? '—'}</span>
        <span className="stat-label">Today</span>
      </div>
      <div className="stat-item">
        <span className="stat-num">{(stats.avg_score * 100).toFixed(0)}%</span>
        <span className="stat-label">Avg Score</span>
      </div>
      <div className="stat-divider" />
      {stats.by_strategy_type?.slice(0, 4).map(t => (
        <div key={t.strategy_type} className="stat-item">
          <span className="stat-num">{t.n}</span>
          <span className="stat-label">{t.strategy_type?.replace(/_/g, ' ')}</span>
        </div>
      ))}
    </div>
  )
}
