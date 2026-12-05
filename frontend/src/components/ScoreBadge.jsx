export function ScoreBadge({ label, value, suffix = "%", tone = "blue" }) {
  const display = value === null || value === undefined ? "—" : `${value}${suffix}`;
  const styles = {
    blue: "border-blue-500/30 bg-blue-500/10 text-blue-300",
    emerald: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
    amber: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    rose: "border-rose-500/30 bg-rose-500/10 text-rose-300",
    slate: "border-slate-700 bg-slate-800 text-slate-300",
  };

  return (
    <div className={`rounded-lg border px-3 py-2 ${styles[tone] || styles.blue}`}>
      <div className="text-[11px] uppercase tracking-wider opacity-80">{label}</div>
      <div className="mt-0.5 text-lg font-semibold">{display}</div>
    </div>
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
  if (score >= 45) return "blue";
  return "amber";
}
