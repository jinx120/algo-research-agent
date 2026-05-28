import StrategyCard from './StrategyCard'

const TYPE_COLORS = {
  momentum:        '#3498db',
  mean_reversion:  '#e74c3c',
  ml_prediction:   '#9b59b6',
  arbitrage:       '#2ecc71',
  options:         '#e67e22',
  macro:           '#1abc9c',
  pairs_trading:   '#f39c12',
  market_making:   '#16a085',
  other:           '#95a5a6',
}

function ScoreBadge({ score }) {
  const color = score >= 0.8 ? '#e74c3c' : score >= 0.6 ? '#f39c12' : '#95a5a6'
  return (
    <span style={{
      background: color, color: '#fff',
      padding: '2px 8px', borderRadius: 12,
      fontSize: 12, fontWeight: 700,
    }}>
      {score.toFixed(2)}
    </span>
  )
}

export default function ResearchFeed({ cards, total, page, onPageChange, onSelect, onStar }) {
  const totalPages = Math.ceil(total / 20)

  return (
    <div className="feed">
      <div className="feed-header">
        <span className="feed-count">{total} strategies found</span>
      </div>

      {cards.length === 0 && (
        <div className="empty-state">
          <p>🔍 No cards yet — trigger a pipeline run or wait for the scheduled scan.</p>
        </div>
      )}

      <div className="card-grid">
        {cards.map(card => (
          <StrategyCard
            key={card.id}
            card={card}
            typeColor={TYPE_COLORS[card.strategy_type] || TYPE_COLORS.other}
            onSelect={onSelect}
            onStar={onStar}
          />
        ))}
      </div>

      {totalPages > 1 && (
        <div className="pagination">
          <button
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
          >← Prev</button>
          <span>Page {page} of {totalPages}</span>
          <button
            disabled={page >= totalPages}
            onClick={() => onPageChange(page + 1)}
          >Next →</button>
        </div>
      )}
    </div>
  )
}
