import { useState } from "react";
import { HorizontalBarChart } from "../components/Charts";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { analysisApi } from "../services/api";

export default function BatchPage() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const runAnalysis = async () => {
    setLoading(true);
    setError("");
    try {
      setResult(await analysisApi.batch());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
            Department Duplication Monitor
          </h1>
          <p className="mt-1 text-sm text-[#738196]">
            Run live TF-IDF + KMeans repository clustering to spot similar project groups, domain distribution, and overlap hotspots.
          </p>
        </div>
        <button type="button" onClick={runAnalysis} disabled={loading} className="iq-btn-primary">
          {loading ? "Clustering Proposals..." : "Run Department Analysis"}
        </button>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      {!result && !loading && (
        <div className="iq-card p-10 text-center space-y-2">
          <div className="text-base font-bold text-[#193452]">Ready to scan the departmental repository</div>
          <p className="text-xs text-[#738196]">
            Click “Run Department Analysis” to compute real clusters and overlap hotspots from stored FYP records.
          </p>
        </div>
      )}

      {result && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="iq-card p-5">
              <div className="text-xs text-[#738196]">Stored FYP Records</div>
              <div className="mt-1 text-3xl font-bold text-[#193452]">{result.record_count}</div>
            </div>
            <div className="iq-card p-5">
              <div className="text-xs text-[#738196]">Detected Clusters</div>
              <div className="mt-1 text-3xl font-bold text-[#376DB2]">{result.cluster_count}</div>
            </div>
            <div className="iq-card p-5">
              <div className="text-xs text-[#738196]">Overlap Hotspots (≥35%)</div>
              <div className="mt-1 text-3xl font-bold text-[#92400E]">{result.overlap_hotspots?.length || 0}</div>
            </div>
          </div>

          {result.warning && (
            <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] px-4 py-3 text-xs text-[#92400E]">
              <strong>Method Note:</strong> {result.warning} ({result.method})
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Domain Distribution</h2>
              <HorizontalBarChart
                items={(result.domain_distribution || []).map((d) => ({ label: d.domain, value: d.count }))}
                color="#376DB2"
                emptyText="No domains available."
              />
            </section>
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Academic-Year Comparison</h2>
              <HorizontalBarChart
                items={(result.year_comparison || []).map((y) => ({ label: y.year, value: y.count }))}
                color="#268B80"
                emptyText="No year records available."
              />
            </section>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {(result.clusters || []).map((cluster) => (
              <section key={cluster.cluster_id} className="iq-card p-5 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <h2 className="text-sm font-bold text-[#193452]">{cluster.description}</h2>
                  <StatusPill status={`${cluster.size} projects`} />
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(cluster.representative_keywords || []).map((kw) => (
                    <span key={kw} className="iq-badge bg-[#EEF4FB] text-[#193452] border border-[#D4E2F3] text-[11px]">{kw}</span>
                  ))}
                </div>
                <div className="space-y-1.5 pt-1">
                  {(cluster.members || []).map((m) => (
                    <div key={m.id} className="rounded-lg bg-[#F7F9FC] border border-[#E4EAF1] px-3 py-2 text-xs flex justify-between gap-2">
                      <span className="font-medium text-[#193452]">{m.title}</span>
                      <span className="text-[#738196] shrink-0">{m.domain}</span>
                    </div>
                  ))}
                </div>
              </section>
            ))}
          </div>

          {result.overlap_hotspots?.length > 0 && (
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-sm font-bold text-[#193452]">Overlap Hotspots</h2>
              <div className="space-y-2">
                {result.overlap_hotspots.map((item, idx) => (
                  <div key={idx} className="rounded-xl bg-[#FFFBEB] border border-[#FDE68A] px-4 py-3 text-xs flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-[#193452]">
                      {item.project_a.title} <span className="text-[#92400E] mx-1">&harr;</span> {item.project_b.title}
                    </span>
                    <StatusPill status={`${item.similarity_percent}% overlap`} />
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
