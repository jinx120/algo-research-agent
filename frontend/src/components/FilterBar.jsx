const STRATEGY_TYPES = [
  '', 'momentum', 'mean_reversion', 'ml_prediction',
  'arbitrage', 'options', 'macro', 'pairs_trading', 'market_making', 'other'
]

export default function FilterBar({ filters, onChange }) {
  const set = (key, val) => onChange({ ...filters, [key]: val })

  return (
    <div className="filter-bar">
      <h3>🔎 Filters</h3>

      <div className="filter-group">
        <label>Search</label>
        <input
          type="text"
          placeholder="keyword..."
          value={filters.search}
          onChange={e => set('search', e.target.value)}
          className="filter-input"
        />
      </div>

      <div className="filter-group">
        <label>Strategy Type</label>
        <select
          value={filters.strategy_type}
          onChange={e => set('strategy_type', e.target.value)}
          className="filter-select"
        >
          {STRATEGY_TYPES.map(t => (
            <option key={t} value={t}>{t || 'All Types'}</option>
          ))}
        </select>
      </div>

      <div className="filter-group">
        <label>Source</label>
        <select
          value={filters.source_type}
          onChange={e => set('source_type', e.target.value)}
          className="filter-select"
        >
          <option value="">All Sources</option>
          <option value="reddit">💬 Reddit</option>
          <option value="arxiv">📄 arXiv</option>
          <option value="web">🌐 Web</option>
        </select>
      </div>

      <div className="filter-group">
        <label>Min Score: <strong>{filters.min_score.toFixed(1)}</strong></label>
        <input
          type="range"
          min="0" max="1" step="0.05"
          value={filters.min_score}
          onChange={e => set('min_score', parseFloat(e.target.value))}
          className="filter-range"
        />
      </div>

      <div className="filter-group">
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={filters.starred_only}
            onChange={e => set('starred_only', e.target.checked)}
          />
          ★ Starred only
        </label>
      </div>

      <button
        className="reset-btn"
        onClick={() => onChange({ strategy_type: '', source_type: '', min_score: 0, starred_only: false, search: '' })}
      >
        Reset Filters
      </button>
    </div>
  )
}
