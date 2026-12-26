import { useEffect, useState } from "react";
import AnalysisResultsPanel from "../components/AnalysisResultsPanel";
import { DeleteConfirmationModal } from "../components/Modal";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { IconCopyCheck, IconSearch, IconSparkle, IconUpload } from "../components/Icons";
import { StatusPill } from "../components/ScoreBadge";
import { analysisApi, papersApi, projectsApi } from "../services/api";

const INITIAL_IDEA = {
  title: "",
  domain: "",
  abstract: "",
  problem_statement: "",
  methodology: "",
  keywords: "",
};

export default function DuplicationDetectorPage() {
  const [activeTab, setActiveTab] = useState("idea");

  // Option A — Assess a Research Idea
  const [ideaForm, setIdeaForm] = useState(INITIAL_IDEA);
  const [ideaResult, setIdeaResult] = useState(null);
  const [externalMatches, setExternalMatches] = useState([]);
  const [ideaLoading, setIdeaLoading] = useState(false);
  const [importingId, setImportingId] = useState(null);

  // Option B — Analyze a Research Document
  const [papers, setPapers] = useState([]);
  const [projects, setProjects] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [projectId, setProjectId] = useState("");
  const [uploading, setUploading] = useState(false);
  const [selectedPaper, setSelectedPaper] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    Promise.all([papersApi.list(), projectsApi.list()])
      .then(([paperList, projList]) => {
        setPapers(paperList);
        setProjects(projList);
        if (paperList.length > 0) setSelectedPaper(paperList[0]);
      })
      .catch(() => {});
  }, []);

  const handleIdeaAssess = async (e) => {
    e.preventDefault();
    setIdeaLoading(true);
    setError("");
    setSuccess("");
    try {
      const [analysisRes, extRes] = await Promise.all([
        analysisApi.quick(ideaForm),
        papersApi
          .externalSearch({ query: ideaForm.title, limit: 5, sources: ["semantic_scholar", "dblp"] })
          .catch(() => ({ records: [] })),
      ]);
      setIdeaResult(analysisRes);
      setExternalMatches(extRes?.records || []);
      setSuccess("Research idea assessed against accessible records and available scholarly sources.");
    } catch (err) {
      setError(err.message);
    } finally {
      setIdeaLoading(false);
    }
  };

  const handleImportExternal = async (rec) => {
    const extId = rec.external_ids?.DOI || rec.external_ids?.dblp || rec.url || rec.title.slice(0, 60);
    setImportingId(extId);
    setError("");
    try {
      await papersApi.externalImport({
        title: rec.title.slice(0, 255),
        abstract: rec.abstract || "",
        authors: rec.authors || [],
        publication: rec.publication || "",
        year: rec.year || null,
        source: rec.source,
        external_id: String(extId),
        url: rec.url || "",
      });
      setSuccess(`Imported “${rec.title}” into the comparison corpus.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setImportingId(null);
    }
  };

  const validateAndSelectFile = (file) => {
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx") && !lower.endsWith(".txt") && !lower.endsWith(".md")) {
      setError("Unsupported format. Please upload a .pdf, .docx, .txt, or .md file.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError("File exceeds the 10 MB upload limit.");
      return;
    }
    setError("");
    setSelectedFile(file);
  };

  const handleUploadDocument = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Select or drop a .pdf, .docx, .txt, or .md file first.");
      return;
    }
    setUploading(true);
    setError("");
    setSuccess("");
    try {
      const created = await papersApi.upload(selectedFile, projectId || null);
      setPapers((prev) => [created, ...prev]);
      setSelectedPaper(created);
      setSelectedFile(null);
      setSuccess(`Analyzed “${created.filename}” successfully.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleDeletePaper = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await papersApi.remove(deleteTarget.id);
      setPapers((prev) => prev.filter((p) => p.id !== deleteTarget.id));
      if (selectedPaper?.id === deleteTarget.id) setSelectedPaper(null);
      setSuccess(`Removed “${deleteTarget.filename}”.`);
      setDeleteTarget(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-1.5 rounded-full bg-[#E8F5F3] border border-[#C4E7E2] px-2.5 py-0.5 text-[11px] font-semibold text-[#19635B] mb-2">
          <IconCopyCheck className="h-3.5 w-3.5" />
          Research Duplication Intelligence
        </div>
        <h1 className="text-2xl font-bold tracking-tight text-[#193452]">
          Research Duplication Detector
        </h1>
        <p className="mt-1 text-sm text-[#738196]">
          Compare a research idea or upload a manuscript (.pdf, .docx, .txt, .md) against existing
          records. Similarity scores indicate text overlap — never proof of plagiarism or AI authorship.
        </p>
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {/* Two Clear Mode Tabs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <button
          type="button"
          onClick={() => setActiveTab("idea")}
          className={`iq-card p-4 text-left transition-all cursor-pointer ${
            activeTab === "idea"
              ? "border-[#376DB2] ring-2 ring-[#376DB2]/15 bg-white"
              : "bg-[#F7F9FC] hover:bg-white"
          }`}
        >
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#EEF4FB] text-[#376DB2]">
              <IconSparkle className="h-4.5 w-4.5" />
            </div>
            <div>
              <div className="text-sm font-bold text-[#193452]">Option A — Assess a Research Idea</div>
              <div className="text-xs text-[#738196]">Check overlap, gaps &amp; external scholarly sources</div>
            </div>
          </div>
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("document")}
          className={`iq-card p-4 text-left transition-all cursor-pointer ${
            activeTab === "document"
              ? "border-[#268B80] ring-2 ring-[#268B80]/15 bg-white"
              : "bg-[#F7F9FC] hover:bg-white"
          }`}
        >
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#E8F5F3] text-[#268B80]">
              <IconUpload className="h-4.5 w-4.5" />
            </div>
            <div>
              <div className="text-sm font-bold text-[#193452]">Option B — Analyze a Research Document</div>
              <div className="text-xs text-[#738196]">Upload PDF, DOCX, TXT or MD for section &amp; overlap check</div>
            </div>
          </div>
        </button>
      </div>

      {/* Option A: Idea Mode */}
      {activeTab === "idea" && (
        <div className="space-y-6">
          <form onSubmit={handleIdeaAssess} className="iq-card p-5 sm:p-6 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="iq-label" htmlFor="dd-title">Research Idea Title *</label>
                <input id="dd-title" required minLength={4} className="iq-input" value={ideaForm.title} onChange={(e) => setIdeaForm({ ...ideaForm, title: e.target.value })} placeholder="e.g., Roman Urdu Aspect Sentiment Analysis" />
              </div>
              <div>
                <label className="iq-label" htmlFor="dd-domain">Research Domain *</label>
                <input id="dd-domain" required minLength={2} className="iq-input" value={ideaForm.domain} onChange={(e) => setIdeaForm({ ...ideaForm, domain: e.target.value })} placeholder="e.g., Natural Language Processing" />
              </div>
            </div>
            <div>
              <label className="iq-label" htmlFor="dd-abs">Idea Description / Abstract *</label>
              <textarea id="dd-abs" required minLength={20} rows={3} className="iq-input" value={ideaForm.abstract} onChange={(e) => setIdeaForm({ ...ideaForm, abstract: e.target.value })} placeholder="Describe your research idea, context, and target contribution..." />
            </div>
            <div>
              <label className="iq-label" htmlFor="dd-prob">Problem Statement *</label>
              <textarea id="dd-prob" required minLength={15} rows={2} className="iq-input" value={ideaForm.problem_statement} onChange={(e) => setIdeaForm({ ...ideaForm, problem_statement: e.target.value })} placeholder="What limitation or open question motivates this research?" />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="iq-label" htmlFor="dd-method">Proposed Approach / Methodology</label>
                <input id="dd-method" className="iq-input" value={ideaForm.methodology} onChange={(e) => setIdeaForm({ ...ideaForm, methodology: e.target.value })} placeholder="Optional approach summary" />
              </div>
              <div>
                <label className="iq-label" htmlFor="dd-kw">Keywords</label>
                <input id="dd-kw" className="iq-input" value={ideaForm.keywords} onChange={(e) => setIdeaForm({ ...ideaForm, keywords: e.target.value })} placeholder="sentiment, roman urdu, transformer" />
              </div>
            </div>
            <div className="flex justify-end pt-2 border-t border-[#E4EAF1]">
              <button type="submit" disabled={ideaLoading} className="iq-btn-primary">
                <IconSearch className="h-4 w-4" />
                {ideaLoading ? "Searching Corpus & Sources..." : "Assess Research Idea"}
              </button>
            </div>
          </form>

          {ideaResult && <AnalysisResultsPanel analysis={ideaResult} />}

          {externalMatches.length > 0 && (
            <section className="iq-card p-5 space-y-3">
              <h2 className="text-base font-bold text-[#193452]">External Scholarly References Found</h2>
              <p className="text-xs text-[#738196]">
                Retrieved live from Semantic Scholar / DBLP. Import relevant papers into the comparison corpus.
              </p>
              <div className="space-y-2.5">
                {externalMatches.map((rec, idx) => {
                  const extId = rec.external_ids?.DOI || rec.external_ids?.dblp || rec.url || rec.title.slice(0, 60);
                  return (
                    <div key={`${extId}-${idx}`} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 flex-1">
                        <div className="font-semibold text-sm text-[#193452]">{rec.title}</div>
                        <div className="mt-0.5 text-xs text-[#738196]">
                          {(rec.authors || []).slice(0, 3).join(", ")} {rec.year ? `(${rec.year})` : ""} &middot; {rec.publication || rec.source}
                        </div>
                        {rec.url && (
                          <a href={rec.url} target="_blank" rel="noreferrer" className="text-xs font-medium text-[#376DB2] hover:underline">
                            Open source reference
                          </a>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => handleImportExternal(rec)}
                        disabled={importingId === extId}
                        className="iq-btn-secondary text-xs py-1.5 px-3"
                      >
                        {importingId === extId ? "Importing..." : "Import to Corpus"}
                      </button>
                    </div>
                  );
                })}
              </div>
            </section>
          )}
        </div>
      )}

      {/* Option B: Document Mode */}
      {activeTab === "document" && (
        <div className="space-y-6">
          <form onSubmit={handleUploadDocument} className="iq-card p-5 sm:p-6 space-y-4">
            <div
              onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                validateAndSelectFile(e.dataTransfer.files?.[0]);
              }}
              className={`rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
                dragActive ? "border-[#268B80] bg-[#E8F5F3]" : "border-[#CBD7E6] bg-[#F7F9FC]"
              }`}
            >
              <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-white border border-[#E4EAF1] text-[#268B80] mb-3">
                <IconUpload className="h-5 w-5" />
              </div>
              <p className="text-sm font-semibold text-[#193452]">
                {selectedFile ? selectedFile.name : "Drag & drop your research document here"}
              </p>
              <p className="mt-1 text-xs text-[#738196]">
                Supports .pdf, .docx, .txt, .md up to 10 MB
              </p>
              <label className="iq-btn-secondary mt-4 inline-flex cursor-pointer">
                Choose File
                <input
                  type="file"
                  accept=".pdf,.docx,.txt,.md"
                  className="hidden"
                  onChange={(e) => validateAndSelectFile(e.target.files?.[0])}
                />
              </label>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-end">
              <div>
                <label className="iq-label" htmlFor="dd-proj">Link to FYP Proposal (Optional)</label>
                <select id="dd-proj" className="iq-input" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
                  <option value="">Standalone document check</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>{p.title}</option>
                  ))}
                </select>
              </div>
              <div className="flex justify-end">
                <button type="submit" disabled={uploading || !selectedFile} className="iq-btn-accent w-full md:w-auto">
                  {uploading ? "Extracting & Analyzing..." : "Analyze Document"}
                </button>
              </div>
            </div>
          </form>

          {/* Selected Paper Details */}
          {selectedPaper && (
            <section className="iq-card p-5 sm:p-6 space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E4EAF1] pb-4">
                <div>
                  <h2 className="text-lg font-bold text-[#193452]">{selectedPaper.filename}</h2>
                  <p className="text-xs text-[#738196] mt-0.5">
                    {selectedPaper.file_type.toUpperCase()} &middot; {selectedPaper.page_count} page(s) &middot; {selectedPaper.word_count} words
                  </p>
                </div>
                <StatusPill status={`${selectedPaper.duplication_score}% overlap`} />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-xl bg-[#F7F9FC] border border-[#E4EAF1] p-4 space-y-2">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#738196]">Detected Sections</div>
                  <div className="flex flex-wrap gap-1.5">
                    {(selectedPaper.detected_sections || []).map((sec) => (
                      <span key={sec} className="iq-badge bg-[#ECFDF5] text-[#166534] border border-[#C6EBD9]">{sec}</span>
                    ))}
                    {(!selectedPaper.detected_sections?.length) && (
                      <span className="text-xs text-[#738196]">No standard sections detected.</span>
                    )}
                  </div>
                </div>

                <div className="rounded-xl bg-[#F7F9FC] border border-[#E4EAF1] p-4 space-y-2">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#738196]">Distinctive Keywords</div>
                  <div className="flex flex-wrap gap-1.5">
                    {(selectedPaper.summary_notes?.distinctive_contributions || selectedPaper.top_keywords || []).slice(0, 10).map((kw) => (
                      <span key={kw} className="iq-badge bg-white text-[#193452] border border-[#E4EAF1]">{kw}</span>
                    ))}
                  </div>
                </div>
              </div>

              {selectedPaper.summary_notes?.preview_excerpt && (
                <div className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-4 space-y-1.5">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#738196]">Document Preview Excerpt</div>
                  <p className="text-xs leading-relaxed text-[#243247] whitespace-pre-wrap">
                    {selectedPaper.summary_notes.preview_excerpt}
                  </p>
                </div>
              )}

              {/* Overlap Evidence */}
              <div className="space-y-2">
                <h3 className="text-sm font-bold text-[#193452]">Closest Matching Sources</h3>
                {!selectedPaper.matched_projects?.length ? (
                  <p className="text-xs text-[#738196]">No overlapping records matched in the accessible reference corpus.</p>
                ) : (
                  selectedPaper.matched_projects.map((match, idx) => (
                    <div key={`${match.id}-${idx}`} className="rounded-xl border border-[#E4EAF1] bg-[#F7F9FC] p-3.5 text-xs space-y-1">
                      <div className="flex justify-between gap-2 font-semibold text-[#193452]">
                        <span>{match.title}</span>
                        <span>{match.similarity_percent}% match</span>
                      </div>
                      <div className="text-[#738196]">Source: {match.source} &middot; Shared: {(match.shared_terms || []).join(", ") || "—"}</div>
                    </div>
                  ))
                )}
              </div>

              {/* Honest AI-Writing Assessment Notice */}
              <div className="rounded-xl border border-[#FDE68A] bg-[#FFFBEB] p-4 text-xs text-[#92400E] space-y-1">
                <div className="font-semibold">AI-Writing Assessment &amp; Interpretation Notice</div>
                <p>
                  {selectedPaper.summary_notes?.ai_writing_assessment?.message ||
                    "A validated AI-authorship classifier is not configured in this environment. Stylistic clarity and lexical overlap metrics are provided instead."}
                </p>
                <p className="font-medium">
                  Similarity scores indicate text overlap only and are never proof of plagiarism or AI authorship.
                </p>
              </div>
            </section>
          )}

          {/* History Table */}
          <section className="iq-card overflow-hidden">
            <div className="px-5 py-4 border-b border-[#E4EAF1]">
              <h2 className="text-sm font-bold text-[#193452]">Analyzed Documents History</h2>
            </div>
            {papers.length === 0 ? (
              <div className="p-6 text-center text-xs text-[#738196]">No documents analyzed yet.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#F7F9FC] text-[#738196] border-b border-[#E4EAF1]">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Document</th>
                      <th className="px-4 py-3 font-semibold">Type</th>
                      <th className="px-4 py-3 font-semibold">Words</th>
                      <th className="px-4 py-3 font-semibold">Overlap</th>
                      <th className="px-5 py-3 font-semibold text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E4EAF1]">
                    {papers.map((p) => (
                      <tr key={p.id} className={selectedPaper?.id === p.id ? "bg-[#EEF4FB]/40" : "hover:bg-[#F7F9FC]"}>
                        <td className="px-5 py-3 font-semibold text-[#193452]">{p.filename}</td>
                        <td className="px-4 py-3 uppercase text-[#738196]">{p.file_type}</td>
                        <td className="px-4 py-3 text-[#243247]">{p.word_count}</td>
                        <td className="px-4 py-3"><StatusPill status={`${p.duplication_score}%`} /></td>
                        <td className="px-5 py-3 text-right space-x-3">
                          <button type="button" onClick={() => setSelectedPaper(p)} className="font-semibold text-[#376DB2] hover:underline cursor-pointer">View</button>
                          <button type="button" onClick={() => setDeleteTarget(p)} className="font-semibold text-[#B91C1C] hover:underline cursor-pointer">Delete</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}

      <DeleteConfirmationModal
        open={Boolean(deleteTarget)}
        itemName={deleteTarget?.filename}
        itemType="Document Analysis"
        impactText="This deletes the saved analysis record from your history."
        loading={deleting}
        onConfirm={handleDeletePaper}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
