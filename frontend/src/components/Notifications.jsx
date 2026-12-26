export function SuccessNotification({ message, onClose }) {
  if (!message) return null;
  return (
    <div
      className="rounded-xl border border-[#C6EBD9] bg-[#ECFDF5] px-4 py-3 text-sm text-[#166534] shadow-sm"
      role="status"
      aria-live="polite"
    >
      <div className="flex items-start justify-between gap-3">
        <span>
          <strong className="mr-1.5 font-semibold">Success:</strong>
          {message}
        </span>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="shrink-0 text-xs font-semibold text-[#166534] hover:underline cursor-pointer"
            aria-label="Dismiss success notification"
          >
            Dismiss
          </button>
        )}
      </div>
    </div>
  );
}

export function ErrorNotification({ message, onClose }) {
  if (!message) return null;
  return (
    <div
      className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-4 py-3 text-sm text-[#991B1B] shadow-sm"
      role="alert"
      aria-live="assertive"
    >
      <div className="flex items-start justify-between gap-3">
        <span>
          <strong className="mr-1.5 font-semibold">Error:</strong>
          {message}
        </span>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="shrink-0 text-xs font-semibold text-[#991B1B] hover:underline cursor-pointer"
            aria-label="Dismiss error notification"
          >
            Dismiss
          </button>
        )}
      </div>
    </div>
  );
}
