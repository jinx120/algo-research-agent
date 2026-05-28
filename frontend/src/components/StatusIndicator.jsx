export default function StatusIndicator({ status, onTrigger }) {
  if (!status) return null

  const isRunning = status.status === 'running'
  const isError   = status.status === 'error'

  return (
    <div className="status-indicator">
      <div className={`status-dot ${status.status}`} title={status.status} />
      <div className="status-info">
        <span className="status-text">
          {isRunning ? '⚙️ Scanning...' : isError ? '❌ Error' : '✅ Idle'}
        </span>
        {status.next_run && !isRunning && (
          <span className="next-run">
            Next: {new Date(status.next_run).toLocaleTimeString()}
          </span>
        )}
      </div>
      <button
        className="run-btn"
        onClick={onTrigger}
        disabled={isRunning}
        title="Trigger manual scan"
      >
        {isRunning ? '⏳' : '▶ Scan Now'}
      </button>
    </div>
  )
}
