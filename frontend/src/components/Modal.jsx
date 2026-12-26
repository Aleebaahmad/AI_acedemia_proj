import { useEffect, useRef } from "react";

export function ConfirmationModal({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  onConfirm,
  onCancel,
  loading = false,
  tone = "danger",
  icon,
  children,
}) {
  const cancelRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    cancelRef.current?.focus();

    const handleKeyDown = (event) => {
      if (event.key === "Escape" && !loading) onCancel();
    };
    document.addEventListener("keydown", handleKeyDown);
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, loading, onCancel]);

  if (!open) return null;

  const confirmClasses =
    tone === "danger"
      ? "bg-[#B91C1C] hover:bg-[#991B1B] focus:ring-red-400"
      : "bg-[#376DB2] hover:bg-[#2C5A96] focus:ring-blue-400";

  return (
    <div
      className="fixed inset-0 z-[70] flex items-center justify-center bg-[#193452]/40 px-4 py-6 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirmation-modal-title"
      aria-describedby="confirmation-modal-description"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !loading) onCancel();
      }}
    >
      <div className="w-full max-w-md rounded-2xl border border-[#E4EAF1] bg-white shadow-2xl">
        <div className="p-5 sm:p-6">
          <div className="flex items-start gap-4">
            <div
              className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border text-base font-bold ${
                tone === "danger"
                  ? "border-[#FECACA] bg-[#FEF2F2] text-[#B91C1C]"
                  : "border-[#D4E2F3] bg-[#EEF4FB] text-[#376DB2]"
              }`}
              aria-hidden="true"
            >
              {icon || (tone === "danger" ? "!" : "i")}
            </div>
            <div className="min-w-0">
              <h2 id="confirmation-modal-title" className="text-lg font-semibold text-[#193452]">
                {title}
              </h2>
              <p id="confirmation-modal-description" className="mt-1.5 text-sm leading-6 text-[#738196]">
                {description}
              </p>
            </div>
          </div>
          {children && <div className="mt-5">{children}</div>}
        </div>
        <div className="flex flex-col-reverse gap-2.5 border-t border-[#E4EAF1] bg-[#F7F9FC] rounded-b-2xl px-5 py-4 sm:flex-row sm:justify-end sm:px-6">
          <button
            ref={cancelRef}
            type="button"
            disabled={loading}
            onClick={onCancel}
            className="iq-btn-secondary"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={onConfirm}
            className={`rounded-[10px] px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60 transition-colors cursor-pointer ${confirmClasses}`}
          >
            {loading ? "Processing..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

export function DeleteConfirmationModal({
  open,
  itemName,
  itemType = "item",
  impactText,
  loading,
  onConfirm,
  onCancel,
}) {
  return (
    <ConfirmationModal
      open={open}
      title={`Delete ${itemType}`}
      description={`This will permanently remove ${itemName ? `“${itemName}”` : `this ${itemType.toLowerCase()}`}. ${impactText}`}
      confirmLabel={loading ? "Deleting..." : `Delete ${itemType}`}
      loading={loading}
      onConfirm={onConfirm}
      onCancel={onCancel}
      tone="danger"
    />
  );
}

export function PermissionModal({
  open,
  title = "Permission required",
  description,
  onCancel,
  onConfirm,
  confirmLabel = "Request access",
}) {
  return (
    <ConfirmationModal
      open={open}
      title={title}
      description={description}
      confirmLabel={confirmLabel}
      cancelLabel="Not now"
      tone="info"
      onCancel={onCancel}
      onConfirm={onConfirm}
      icon="P"
    />
  );
}

export function AccessDeniedModal({ open, onCancel, onReturn }) {
  return (
    <ConfirmationModal
      open={open}
      title="Access denied"
      description="You do not have permission to access this resource. Return to an available workspace or sign in with an authorized account."
      confirmLabel="Return"
      cancelLabel="Close"
      tone="info"
      icon="A"
      onCancel={onCancel}
      onConfirm={onReturn}
    />
  );
}

export function SessionExpiredModal({ open, onSignIn }) {
  return (
    <ConfirmationModal
      open={open}
      title="Session expired"
      description="Your authentication session is no longer active. Sign in again to continue where you left off."
      confirmLabel="Sign in"
      cancelLabel="Close"
      tone="info"
      icon="S"
      onCancel={onSignIn}
      onConfirm={onSignIn}
    />
  );
}

export function LoadingDialog({
  open,
  title = "Processing",
  description = "Please wait while AcademiaIQ completes this action.",
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-[80] flex items-center justify-center bg-[#193452]/35 px-4 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="w-full max-w-sm rounded-2xl border border-[#E4EAF1] bg-white p-6 text-center shadow-2xl">
        <div
          className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-[#E4EAF1] border-t-[#376DB2]"
          aria-hidden="true"
        />
        <h2 className="mt-4 text-base font-semibold text-[#193452]">{title}</h2>
        <p className="mt-1.5 text-sm text-[#738196]">{description}</p>
      </div>
    </div>
  );
}
