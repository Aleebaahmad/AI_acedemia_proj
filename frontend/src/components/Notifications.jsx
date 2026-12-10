export function SuccessNotification({ message, onClose }) {
  if (!message) return null;
  return (
    <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-200 shadow-lg" role="status" aria-live="polite">
      <div className="flex items-start justify-between gap-3">
        <span><strong className="mr-1">Success:</strong>{message}</span>
        {onClose && <button type="button" onClick={onClose} className="shrink-0 text-emerald-300 hover:text-white" aria-label="Dismiss success notification">Close</button>}
      </div>
    </div>
  );
}

export function ErrorNotification({ message, onClose }) {
  if (!message) return null;
  return (
    <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200 shadow-lg" role="alert" aria-live="assertive">
      <div className="flex items-start justify-between gap-3">
        <span><strong className="mr-1">Error:</strong>{message}</span>
        {onClose && <button type="button" onClick={onClose} className="shrink-0 text-rose-300 hover:text-white" aria-label="Dismiss error notification">Close</button>}
      </div>
    </div>
  );
}
