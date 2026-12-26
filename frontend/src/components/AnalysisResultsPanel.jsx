import { MetricBar } from "./Charts";
import { ScoreBadge, StatusPill, getDuplicationTone, getNoveltyTone } from "./ScoreBadge";

export default function AnalysisResultsPanel({ analysis }) {
  if (!analysis) return null;

  const { duplication, novelty, quality } = analysis;
  const matches = duplication?.matches || [];
  const commonConcepts = novelty?.common_concepts || [];
  const overlappingObjectives = novelty?.overlapping_objectives || [];
  const similarProblems = novelty?.similar_problem_statements || [];
  const distinctiveAspects = novelty?.distinctive_aspects || [];
  const limitations = novelty?.evidence_limitations || [];
  const recommendations = novelty?.recommendations || [];

  return (
    <div className="space-y-5">
      {/* Top Score Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <ScoreBadge
          label="Novelty Assessment"
          value={novelty?.novelty_score}
          tone={getNoveltyTone(novelty?.novelty_score)}
        />
        <ScoreBadge
          label="Similarity Overlap"
          value={duplication?.duplication_score}
          tone={getDuplicationTone(duplication?.duplication_score)}
        />
        <ScoreBadge
          label="Academic Clarity"
          value={quality?.clarity_score}
          tone={getNoveltyTone(quality?.clarity_score)}
        />
      </div>

      {/* Classification & Breakdown Bars */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-5">
        <section className="iq-card p-5 lg:col-span-3 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-base font-semibold text-[#193452]">Readiness &amp; Evidence Breakdown</h3>
              <p className="mt-0.5 text-xs text-[#738196]">
                Computed transparently from observable proposal text and repository comparisons.
              </p>
            </div>
            {novelty?.classification && <StatusPill status={novelty.classification} />}
          </div>
          <p className="text-sm leading-relaxed text-[#243247]">{novelty?.basis}</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3.5 pt-1">
            <MetricBar label="Methodology Readiness" value={novelty?.methodology_readiness_score ?? 0} color="#376DB2" />
            <MetricBar label="Objective Clarity" value={novelty?.objective_clarity_score ?? 0} color="#268B80" />
            <MetricBar label="Feasibility Signals" value={novelty?.feasibility_score ?? 0} color="#193452" />
            <MetricBar label="Lexical Diversity" value={novelty?.lexical_diversity_percent ?? 0} color="#3B82A6" />
          </div>
        </section>

        <section className="iq-card p-5 lg:col-span-2 space-y-3">
          <h3 className="text-base font-semibold text-[#193452]">Distinctive Aspects</h3>
          <ul className="space-y-2 text-sm text-[#243247]">
            {distinctiveAspects.length > 0 ? (
              distinctiveAspects.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#268B80] shrink-0" />
                  <span>{item}</span>
                </li>
              ))
            ) : (
              <li className="text-[#738196]">Add methodology and dataset details to highlight uniqueness.</li>
            )}
          </ul>
          {commonConcepts.length > 0 && (
            <div className="pt-2 border-t border-[#E4EAF1]">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-[#738196] mb-2">
                Common Research Concepts
              </div>
              <div className="flex flex-wrap gap-1.5">
                {commonConcepts.map((term) => (
                  <span
                    key={term}
                    className="rounded-md border border-[#E4EAF1] bg-[#F7F9FC] px-2 py-0.5 text-xs font-medium text-[#243247]"
                  >
                    {term}
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Closest Existing FYPs / Similarity Matches */}
      <section className="iq-card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-[#193452]">Closest Existing Records</h3>
            <p className="mt-0.5 text-xs text-[#738196]">{duplication?.note}</p>
          </div>
          <span className="iq-badge border border-[#E4EAF1] bg-[#F7F9FC] text-[#243247]">
            Risk: {duplication?.risk_level || "n/a"} &middot; Corpus: {duplication?.compared_count ?? 0}
          </span>
        </div>

        {matches.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[#D4E2F3] bg-[#F7F9FC] px-4 py-6 text-center text-sm text-[#738196]">
            No overlapping records matched above 0% in the accessible reference corpus.
          </div>
        ) : (
          <div className="space-y-3">
            {matches.map((match, idx) => (
              <div
                key={`${match.id}-${idx}`}
                className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 space-y-2.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-semibold text-[#193452] truncate">{match.title}</div>
                    <div className="mt-0.5 text-xs text-[#738196]">
                      Source: {match.source} &middot; Domain: {match.domain} &middot; Cosine: {match.cosine_percent}% &middot; Jaccard: {match.lexical_jaccard_percent}%
                    </div>
                  </div>
                  <StatusPill
                    status={
                      match.similarity_percent >= 55
                        ? `${match.similarity_percent}% high overlap`
                        : match.similarity_percent >= 25
                          ? `${match.similarity_percent}% moderate`
                          : `${match.similarity_percent}% low`
                    }
                  />
                </div>
                <div className="h-1.5 w-full rounded-full bg-[#E4EAF1] overflow-hidden">
                  <div
                    className="h-full rounded-full"
                    style={{
                      width: `${Math.min(100, Math.max(2, match.similarity_percent))}%`,
                      backgroundColor:
                        match.similarity_percent >= 55
                          ? "#B91C1C"
                          : match.similarity_percent >= 25
                            ? "#D97706"
                            : "#268B80",
                    }}
                  />
                </div>
                {match.shared_terms?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-0.5">
                    {match.shared_terms.map((term) => (
                      <span
                        key={term}
                        className="rounded-md bg-white border border-[#E4EAF1] px-2 py-0.5 text-[11px] font-medium text-[#243247]"
                      >
                        {term}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Overlapping Objectives & Similar Problem Statements */}
      {(overlappingObjectives.length > 0 || similarProblems.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {overlappingObjectives.length > 0 && (
            <section className="iq-card p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-[#193452]">Overlapping Objectives</h3>
              <ul className="space-y-2 text-xs text-[#243247]">
                {overlappingObjectives.map((item, idx) => (
                  <li key={idx} className="rounded-lg bg-[#FFFBEB] border border-[#FDE68A] px-3 py-2 text-[#92400E]">
                    {item}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {similarProblems.length > 0 && (
            <section className="iq-card p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-[#193452]">Similar Problem Statements</h3>
              <ul className="space-y-2 text-xs text-[#243247]">
                {similarProblems.map((item, idx) => (
                  <li key={idx} className="rounded-lg bg-[#F7F9FC] border border-[#E4EAF1] px-3 py-2">
                    <div className="font-semibold text-[#193452]">
                      {item.title} ({item.similarity_percent}%)
                    </div>
                    <div className="mt-0.5 text-[#738196]">
                      Shared terms: {(item.shared_terms || []).join(", ") || "—"}
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}

      {/* Recommendations & Academic Clarity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section className="iq-card p-5 space-y-3">
          <h3 className="text-base font-semibold text-[#193452]">Suggested Improvements</h3>
          <ul className="space-y-2 text-sm text-[#243247]">
            {recommendations.map((rec, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#EEF4FB] text-[11px] font-bold text-[#376DB2]">
                  {idx + 1}
                </span>
                <span>{rec}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="iq-card p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-[#193452]">Academic Tone &amp; Clarity</h3>
            <StatusPill status={quality?.tone_label || "neutral"} />
          </div>
          <div className="text-xs text-[#738196]">
            {quality?.word_count ?? 0} words &middot; {quality?.sentence_count ?? 0} sentences &middot; Avg{" "}
            {quality?.average_sentence_length ?? 0} words/sentence
          </div>
          <ul className="space-y-1.5 text-sm text-[#243247]">
            {(quality?.suggestions || []).map((sug, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-2 h-1.5 w-1.5 rounded-full bg-[#376DB2] shrink-0" />
                <span>{sug}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>

      {/* Evidence & Limitations */}
      {limitations.length > 0 && (
        <section className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-4 space-y-1.5">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#92400E]">
            Evidence &amp; Limitations
          </div>
          <ul className="space-y-1 text-xs text-[#92400E]">
            {limitations.map((item, idx) => (
              <li key={idx}>&bull; {item}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
