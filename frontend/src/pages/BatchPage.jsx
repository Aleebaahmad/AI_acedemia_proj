import { useState } from "react";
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
          <h1 className="text-2xl font-bold text-white">Batch Duplication Analysis</h1>
          <p className="mt-1 text-sm text-slate-400">Analyze persisted FYP records by cluster and overlap hotspot.</p>
        </div>
        <button type="button" onClick={runAnalysis} disabled={loading} className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">
          {loading ? "Analyzing..." : "Run Repository Analysis"}
        </button>
      </div>
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">{error}</div>}
      {result && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4"><div className="text-xs text-slate-400">Stored Records</div><div className="mt-1 text-2xl font-bold text-white">{result.record_count}</div></div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4"><div className="text-xs text-slate-400">Clusters</div><div className="mt-1 text-2xl font-bold text-blue-400">{result.cluster_count}</div></div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4"><div className="text-xs text-slate-400">Hotspots</div><div className="mt-1 text-2xl font-bold text-amber-400">{result.overlap_hotspots.length}</div></div>
          </div>
          {result.warning && <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">{result.warning}</div>}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {result.clusters.map((cluster) => (
              <section key={cluster.cluster_id} className="rounded-xl border border-slate-800 bg-slate-900 p-5">
                <h2 className="font-semibold text-white">{cluster.description}</h2>
                <p className="mt-2 text-xs text-slate-400">Keywords: {cluster.representative_keywords.join(", ") || "None"}</p>
                <div className="mt-3 space-y-2">{cluster.members.map((member) => <div key={member.id} className="rounded-lg bg-slate-950 px-3 py-2 text-sm text-slate-200">{member.title}<span className="ml-2 text-xs text-slate-500">{member.domain}</span></div>)}</div>
              </section>
            ))}
          </div>
          {result.overlap_hotspots.length > 0 && (
            <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
              <h2 className="font-semibold text-white">Overlap Hotspots</h2>
              <div className="mt-3 space-y-2">{result.overlap_hotspots.map((item, index) => (
                <div key={`${item.project_a.id}-${item.project_b.id}-${index}`} className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-slate-950 px-3 py-2 text-sm">
                  <span className="text-slate-200">{item.project_a.title} ↔ {item.project_b.title}</span>
                  <span className="text-amber-300">{item.similarity_percent}%</span>
                </div>
              ))}</div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
