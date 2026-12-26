/**
 * Clean, zero-dependency academic data visualization components using CSS & SVG.
 */

export function MetricBar({ label, value = 0, max = 100, color = "#376DB2", suffix = "%" }) {
  const safeVal = Number.isFinite(Number(value)) ? Math.max(0, Number(value)) : 0;
  const pct = max > 0 ? Math.min(100, Math.round((safeVal / max) * 100)) : 0;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2 text-xs">
        <span className="font-medium text-[#243247] truncate">{label}</span>
        <span className="font-semibold text-[#193452] shrink-0">
          {safeVal}
          {suffix}
        </span>
      </div>
      <div className="h-2 w-full rounded-full bg-[#EEF2F7] overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-300"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
}

export function HorizontalBarChart({ items = [], color = "#376DB2", valueSuffix = "", emptyText = "No data yet." }) {
  if (!items.length) {
    return <p className="text-sm text-[#738196] py-4">{emptyText}</p>;
  }
  const maxVal = Math.max(...items.map((item) => Number(item.value) || 0), 1);
  return (
    <div className="space-y-3">
      {items.map((item, idx) => {
        const val = Number(item.value) || 0;
        const pct = Math.max(4, Math.round((val / maxVal) * 100));
        return (
          <div key={`${item.label}-${idx}`} className="space-y-1">
            <div className="flex items-center justify-between gap-3 text-xs">
              <span className="font-medium text-[#243247] truncate">{item.label}</span>
              <span className="font-semibold text-[#193452] shrink-0">
                {val}
                {valueSuffix}
              </span>
            </div>
            <div className="h-2.5 w-full rounded-full bg-[#EEF2F7] overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-300"
                style={{ width: `${pct}%`, backgroundColor: item.color || color }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function DonutSummary({ segments = [], size = 128, centerValue = "0", centerLabel = "Total" }) {
  const strokeWidth = 14;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const total = segments.reduce((sum, s) => sum + (Number(s.value) || 0), 0);
  let cumulative = 0;

  return (
    <div className="flex flex-wrap items-center gap-5">
      <div className="relative shrink-0" style={{ width: size, height: size }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#EEF2F7"
            strokeWidth={strokeWidth}
          />
          {total > 0 &&
            segments.map((seg, idx) => {
              const val = Number(seg.value) || 0;
              if (val <= 0) return null;
              const dash = (val / total) * circumference;
              const offset = -cumulative * circumference;
              cumulative += val / total;
              return (
                <circle
                  key={`${seg.label}-${idx}`}
                  cx={size / 2}
                  cy={size / 2}
                  r={radius}
                  fill="none"
                  stroke={seg.color || "#376DB2"}
                  strokeWidth={strokeWidth}
                  strokeDasharray={`${dash} ${circumference}`}
                  strokeDashoffset={offset}
                  strokeLinecap="butt"
                />
              );
            })}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-xl font-bold text-[#193452]">{centerValue}</span>
          <span className="text-[11px] font-medium text-[#738196]">{centerLabel}</span>
        </div>
      </div>

      <div className="space-y-2 text-xs min-w-[140px]">
        {segments.map((seg, idx) => (
          <div key={`${seg.label}-${idx}`} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-2 text-[#243247]">
              <span className="h-2.5 w-2.5 rounded-full shrink-0" style={{ backgroundColor: seg.color }} />
              {seg.label}
            </span>
            <span className="font-semibold text-[#193452]">{seg.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
