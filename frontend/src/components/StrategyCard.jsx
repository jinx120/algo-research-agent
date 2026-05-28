const SOURCE_ICONS = { reddit: '💬', arxiv: '📄', web: '🌐' }
const SCORE_EMOJI  = (s) => s >= 0.8 ? '🔥' : s >= 0.6 ? '📊' : '📌'

export default function StrategyCard({ card, typeColor, onSelect, onStar }) {
  const upvotes = card.source_meta?.upvotes

  return (
    <div
      className={`strategy-card ${card.starred ? 'starred' : ''}`}
      style={{ borderLeft: `4px solid ${typeColor}` }}
      onClick={() => onSelect(card)}
    >
      <div className="card-header">
        <span className="card-source">
          {SOURCE_ICONS[card.source_type] || '🔍'} {card.source_type.toUpperCase()}
          {upvotes ? ` · ↑${upvotes}` : ''}
        </span>
        <div className="card-header-right">
          <span className="score-badge" data-score={Math.floor(card.total_score * 10)}>
            {SCORE_EMOJI(card.total_score)} {card.total_score.toFixed(2)}
          </span>
          <button
            className={`star-btn ${card.starred ? 'active' : ''}`}
            onClick={(e) => { e.stopPropagation(); onStar(card.id) }}
            title={card.starred ? 'Unstar' : 'Star'}
          >
            {card.starred ? '★' : '☆'}
          </button>
        </div>
      </div>

      <h3 className="card-title">{card.title}</h3>

      <p className="card-hypothesis">{card.hypothesis?.slice(0, 150)}…</p>

      <div className="card-meta">
        <span className="type-badge" style={{ background: typeColor }}>
          {card.strategy_type.replace(/_/g, ' ')}
        </span>
        <span className="meta-item">⏱ {card.timeframe}</span>
        <span className="meta-item">💼 {card.asset_class}</span>
      </div>

      {card.signals?.length > 0 && (
        <div className="card-signals">
          {card.signals.slice(0, 4).map((s, i) => (
            <span key={i} className="signal-tag">{s}</span>
          ))}
          {card.signals.length > 4 && (
            <span className="signal-tag muted">+{card.signals.length - 4} more</span>
          )}
        </div>
      )}
    </div>
  )
}
