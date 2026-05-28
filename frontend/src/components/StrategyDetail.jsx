const TYPE_COLORS = {
  momentum:       '#3498db', mean_reversion: '#e74c3c',
  ml_prediction:  '#9b59b6', arbitrage:      '#2ecc71',
  options:        '#e67e22', macro:          '#1abc9c',
  pairs_trading:  '#f39c12', market_making:  '#16a085',
  other:          '#95a5a6',
}

export default function StrategyDetail({ card, onClose, onStar }) {
  const color = TYPE_COLORS[card.strategy_type] || TYPE_COLORS.other
  const meta  = card.source_meta || {}

  return (
    <div className="detail-panel-inner">
      <div className="detail-toolbar">
        <button className="close-btn" onClick={onClose}>✕</button>
        <button
          className={`star-btn-lg ${card.starred ? 'active' : ''}`}
          onClick={onStar}
        >
          {card.starred ? '★ Starred' : '☆ Star'}
        </button>
      </div>

      <div className="detail-header" style={{ borderBottom: `3px solid ${color}` }}>
        <span className="type-badge-lg" style={{ background: color }}>
          {card.strategy_type.replace(/_/g, ' ')}
        </span>
        <h2>{card.title}</h2>
        <a
          href={card.source_url}
          target="_blank"
          rel="noreferrer"
          className="source-link"
        >
          View Source →
        </a>
      </div>

      <section className="detail-section">
        <h4>💡 Hypothesis</h4>
        <p className="hypothesis-text">{card.hypothesis}</p>
      </section>

      <section className="detail-section">
        <h4>📈 Signals / Indicators</h4>
        <div className="signal-list">
          {card.signals?.length > 0
            ? card.signals.map((s, i) => <span key={i} className="signal-tag">{s}</span>)
            : <span className="muted">Not specified</span>
          }
        </div>
      </section>

      <section className="detail-section metrics-grid">
        <div className="metric">
          <label>Timeframe</label>
          <value>{card.timeframe}</value>
        </div>
        <div className="metric">
          <label>Asset Class</label>
          <value>{card.asset_class}</value>
        </div>
        <div className="metric">
          <label>Total Score</label>
          <value className="score-highlight">{card.total_score?.toFixed(3)}</value>
        </div>
        <div className="metric">
          <label>LLM Confidence</label>
          <value>{card.confidence?.toFixed(3)}</value>
        </div>
        <div className="metric">
          <label>Novelty</label>
          <value>{card.novelty?.toFixed(3)}</value>
        </div>
        <div className="metric">
          <label>Source</label>
          <value>{card.source_type}</value>
        </div>
      </section>

      {meta.key_results && (
        <section className="detail-section">
          <h4>📊 Reported Results</h4>
          <p className="results-text">{meta.key_results}</p>
        </section>
      )}

      {meta.novelty_notes && (
        <section className="detail-section">
          <h4>✨ What Makes This Interesting</h4>
          <p>{meta.novelty_notes}</p>
        </section>
      )}

      {card.tags?.length > 0 && (
        <section className="detail-section">
          <h4>🏷️ Tags</h4>
          <div className="tag-list">
            {card.tags.map((t, i) => (
              <span key={i} className="tag">{t}</span>
            ))}
          </div>
        </section>
      )}

      {card.source_type === 'reddit' && (
        <section className="detail-section">
          <h4>💬 Reddit Context</h4>
          <div className="reddit-meta">
            <span>↑ {meta.upvotes} upvotes</span>
            <span>💬 {meta.comments} comments</span>
            <span>r/{meta.subreddit}</span>
            {meta.flair && <span className="flair">{meta.flair}</span>}
          </div>
        </section>
      )}

      {card.source_type === 'arxiv' && (
        <section className="detail-section">
          <h4>📄 Paper Details</h4>
          <div className="arxiv-meta">
            {meta.authors?.length > 0 && (
              <p><strong>Authors:</strong> {meta.authors.join(', ')}</p>
            )}
            {meta.published && (
              <p><strong>Published:</strong> {meta.published?.split('T')[0]}</p>
            )}
            {meta.pdf_url && (
              <a href={meta.pdf_url} target="_blank" rel="noreferrer" className="pdf-link">
                📥 Download PDF
              </a>
            )}
          </div>
        </section>
      )}

      <div className="detail-footer">
        <small className="card-id">ID: {card.id}</small>
        <small>{card.created_at?.split('T')[0]}</small>
      </div>
    </div>
  )
}
