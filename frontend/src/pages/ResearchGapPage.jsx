import { useEffect, useState } from "react";
import { HorizontalBarChart } from "../components/Charts";
import { IconCompass } from "../components/Icons";
import { ErrorNotification } from "../components/Notifications";
import { gapsApi } from "../services/api";

export default function ResearchGapPage() {
  const [domain, setDomain] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = (d = "") => {
    setLoading(true);
    gapsApi
      .explore(d)
      .then((res) => {
        setData(res);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-[#E8F5F3] border border-[#C4E7E2] px-2.5 py-0.5 text-[11px] font-semibold text-[#19635B] mb-2">
          <IconCompass className="h-3.5 w-3.5" />
          Exploratory Discovery
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Research Gap Explorer</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Discover underexplored areas and potential research directions derived from accessible projects and documented limitations.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          load(domain);
        }}
        className="iq-card p-4 flex flex-wrap gap-3 items-center"
      >
        <input
          type="text"
          className="iq-input flex-1 min-w-[200px]"
          placeholder="Filter by domain or topic (e.g., Healthcare AI, NLP)..."
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
        />
        <button type="submit" className="iq-btn-primary">Explore Directions</button>
      </form>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Analyzing repository coverage...</div>
      ) : data ? (
        <>
          <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] px-4 py-3 text-xs text-[#92400E]">
            <strong>Note:</strong> {data.disclaimer}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Accessible Domain Coverage</h2>
              <HorizontalBarChart
                items={(data.domain_distribution || []).map((d) => ({ label: d.domain, value: d.count }))}
                color="#376DB2"
                emptyText="No accessible projects yet."
              />
            </section>
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Frequent Repository Concepts</h2>
              <HorizontalBarChart
                items={(data.frequent_concepts || []).slice(0, 8).map((c) => ({ label: c.term, value: c.count }))}
                color="#268B80"
                emptyText="Not enough concept text yet."
              />
            </section>
          </div>

          <section className="iq-card p-5 space-y-4">
            <h2 className="text-base font-bold text-[#193452]">Potential Research Directions</h2>
            {!data.potential_directions?.length && !data.underexplored_areas?.length ? (
              <p className="text-xs text-[#738196]">
                Submit projects with documented limitations or import scholarly records to surface potential directions.
              </p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                {(data.potential_directions || []).map((item, idx) => (
                  <div key={idx} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 space-y-1.5">
                    <span className="iq-badge bg-[#E8F5F3] text-[#19635B] border border-[#C4E7E2] text-[10px]">
                      {item.label}
                    </span>
                    <h3 className="text-sm font-bold text-[#193452]">{item.title}</h3>
                    <p className="text-xs text-[#5B6B82] leading-relaxed">{item.evidence}</p>
                  </div>
                ))}
                {(data.underexplored_areas || []).map((area, idx) => (
                  <div key={`area-${idx}`} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 space-y-1.5">
                    <span className="iq-badge bg-[#EEF4FB] text-[#376DB2] border border-[#D4E2F3] text-[10px]">
                      {area.label}
                    </span>
                    <h3 className="text-sm font-bold text-[#193452]">{area.domain}</h3>
                    <p className="text-xs text-[#5B6B82] leading-relaxed">{area.rationale}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
