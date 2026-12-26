export function ScoreBadge({ label, value, suffix = "%", tone = "blue" }) {
  const display = value === null || value === undefined ? "—" : `${value}${suffix}`;
  const styles = {
    blue: "border-[#D4E2F3] bg-[#EEF4FB] text-[#193452]",
    teal: "border-[#C4E7E2] bg-[#E8F5F3] text-[#19635B]",
    emerald: "border-[#C6EBD9] bg-[#ECFDF5] text-[#166534]",
    amber: "border-[#FDE68A] bg-[#FFFBEB] text-[#92400E]",
    rose: "border-[#FECACA] bg-[#FEF2F2] text-[#991B1B]",
    slate: "border-[#E4EAF1] bg-[#F1F5FA] text-[#5B6B82]",
  };

  return (
    <div className={`rounded-xl border px-4 py-3 ${styles[tone] || styles.blue}`}>
      <div className="text-[11px] font-semibold uppercase tracking-wider opacity-80">{label}</div>
      <div className="mt-1 text-2xl font-bold tracking-tight">{display}</div>
    </div>
  );
}

export function StatusPill({ status }) {
  const norm = (status || "").toLowerCase();
  let cls = "bg-[#F1F5FA] text-[#5B6B82] border-[#E4EAF1]";
  if (norm.includes("approved") || norm === "completed" || norm === "novel") {
    cls = "bg-[#ECFDF5] text-[#166534] border-[#C6EBD9]";
  } else if (norm.includes("reject") || norm === "duplicate" || norm === "overdue" || norm === "high") {
    cls = "bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]";
  } else if (norm.includes("revision") || norm.includes("pending") || norm.includes("overlap") || norm === "moderate") {
    cls = "bg-[#FFFBEB] text-[#92400E] border-[#FDE68A]";
  } else if (norm.includes("analyzed") || norm.includes("review") || norm.includes("development")) {
    cls = "bg-[#EEF4FB] text-[#2C5A96] border-[#D4E2F3]";
  }
  const label = (status || "draft").replace(/_/g, " ");
  return (
    <span className={`iq-badge border capitalize ${cls}`}>
      {label}
    </span>
  );
}

export function getDuplicationTone(score) {
  if (score === null || score === undefined) return "slate";
  if (score >= 55) return "rose";
  if (score >= 25) return "amber";
  return "emerald";
}

export function getNoveltyTone(score) {
  if (score === null || score === undefined) return "slate";
  if (score >= 70) return "emerald";
  if (score >= 45) return "teal";
  return "amber";
}
