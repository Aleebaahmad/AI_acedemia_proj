import { ScoreBadge, getDuplicationTone, getNoveltyTone } from "./ScoreBadge";

export default function AnalysisResultsPanel({ analysis }) {
  if (!analysis) return null;

  const { duplication, novelty, quality } = analysis;
  const matches = duplication?.matches || [];

  return (
    <div className="space-y-6">
      {/* Score Overview */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <ScoreBadge
          label="Novelty & Readiness"
          value={novelty?.novelty_score}
          tone={getNoveltyTone(novelty?.novelty_score)}
        />
        <ScoreBadge
          label="Duplication Overlap"
          value={duplication?.duplication_score}
          tone={getDuplicationTone(duplication?.duplication_score)}
        />
        <ScoreBadge
          label="Academic Clarity"
          value={quality?.clarity_score}
          tone={getNoveltyTone(quality?.clarity_score)}
        />
      </div>

      {/* Duplication Breakdown */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-white">Similarity &amp; Duplication Check</h3>
          <span className="rounded-full border border-slate-700 bg-slate-800 px-2.5 py-0.5 text-xs text-slate-300">
            Risk: {duplication?.risk_level || "n/a"} &middot; Corpus: {duplication?.compared_count ?? 0}
          </span>
        </div>
        <p className="text-sm text-slate-300">{duplication?.note}</p>

        {matches.length > 0 && (
          <div className="space-y-2 pt-2">
            {matches.map((match, idx) => (
              <div
                key={`${match.id}-${idx}`}
                className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-slate-100">{match.title}</span>
                  <span className="font-semibold text-amber-300">{match.similarity_percent}% match</span>
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  Source: {match.source} &middot; Domain: {match.domain} &middot; Cosine:{" "}
                  {match.cosine_percent}% &middot; Lexical Jaccard: {match.lexical_jaccard_percent}%
                </div>
                {match.shared_terms?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {match.shared_terms.map((term) => (
                      <span
                        key={term}
                        className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300"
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

      {/* Novelty & Recommendations */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <h3 className="text-base font-semibold text-white">Novelty &amp; Research Readiness</h3>
        <p className="text-sm text-slate-300">{novelty?.basis}</p>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-slate-400">Methodology Readiness</div>
            <div className="mt-1 text-base font-semibold text-slate-100">
              {novelty?.methodology_readiness_score ?? "—"}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-slate-400">Lexical Diversity</div>
            <div className="mt-1 text-base font-semibold text-slate-100">
              {novelty?.lexical_diversity_percent ?? "—"}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-slate-400">Objective Clarity</div>
            <div className="mt-1 text-base font-semibold text-slate-100">
              {novelty?.objective_clarity_score ?? "—"}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-slate-400">Feasibility</div>
            <div className="mt-1 text-base font-semibold text-slate-100">
              {novelty?.feasibility_score ?? "—"}%
            </div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
            <div className="text-slate-400">Corpus Uniqueness</div>
            <div className="mt-1 text-base font-semibold text-slate-100">
              {novelty?.corpus_uniqueness_score !== null &&
              novelty?.corpus_uniqueness_score !== undefined
                ? `${novelty.corpus_uniqueness_score}%`
                : "Pending corpus"}
            </div>
          </div>
        </div>

        {novelty?.recommendations?.length > 0 && (
          <ul className="list-disc pl-5 space-y-1 text-sm text-slate-300">
            {novelty.recommendations.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        )}
      </section>

      {/* Academic Tone & Clarity */}
      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-white">Academic Tone &amp; Clarity</h3>
          <span className="rounded-full border border-blue-500/30 bg-blue-500/10 px-2.5 py-0.5 text-xs text-blue-300">
            {quality?.tone_label}
          </span>
        </div>
        <div className="text-xs text-slate-400">
          {quality?.word_count} words &middot; {quality?.sentence_count} sentences &middot; Avg{" "}
          {quality?.average_sentence_length} words/sentence
        </div>
        {quality?.suggestions?.length > 0 && (
          <ul className="list-disc pl-5 space-y-1 text-sm text-slate-300">
            {quality.suggestions.map((sug, idx) => (
              <li key={idx}>{sug}</li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
