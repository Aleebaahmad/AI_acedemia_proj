import { useEffect, useState } from "react";
import { StatusPill } from "../components/ScoreBadge";
import { ErrorNotification } from "../components/Notifications";
import { facultyApi } from "../services/api";

export default function DecisionHistoryPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    facultyApi
      .decisionHistory()
      .then((data) => {
        setRows(data);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Decision History</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Transparent audit log keeping final faculty decisions separate from original AI scores.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}

      <section className="iq-card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-[#738196]">Loading decision log...</div>
        ) : rows.length === 0 ? (
          <div className="p-10 text-center text-sm text-[#738196]">No proposal decisions recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#F7F9FC] border-b border-[#E4EAF1] text-[#738196]">
                <tr>
                  <th className="px-5 py-3 font-semibold">Proposal</th>
                  <th className="px-4 py-3 font-semibold">Reviewer</th>
                  <th className="px-4 py-3 font-semibold">AI Snapshot</th>
                  <th className="px-4 py-3 font-semibold">Final Decision</th>
                  <th className="px-4 py-3 font-semibold">Reason</th>
                  <th className="px-5 py-3 font-semibold">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E4EAF1]">
                {rows.map((r) => (
                  <tr key={r.id} className="hover:bg-[#F7F9FC]">
                    <td className="px-5 py-3.5 font-semibold text-[#193452]">
                      {r.project_title}
                      <div className="text-[11px] font-normal text-[#738196]">v{r.project_version}</div>
                    </td>
                    <td className="px-4 py-3.5 text-[#243247]">
                      {r.reviewer_name}
                      <div className="text-[11px] text-[#738196] capitalize">{r.reviewer_role}</div>
                    </td>
                    <td className="px-4 py-3.5 text-[#5B6B82]">
                      Novelty: {r.ai_novelty_score ?? "—"}%<br />
                      Sim: {r.ai_duplication_score ?? "—"}%
                    </td>
                    <td className="px-4 py-3.5"><StatusPill status={r.decision} /></td>
                    <td className="px-4 py-3.5 text-[#243247] max-w-xs">{r.reason}</td>
                    <td className="px-5 py-3.5 text-[#738196] whitespace-nowrap">
                      {r.created_at ? new Date(r.created_at).toLocaleDateString() : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
