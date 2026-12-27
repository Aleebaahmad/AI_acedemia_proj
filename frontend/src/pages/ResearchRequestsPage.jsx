import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { researchRequestsApi } from "../services/api";

const NO_EMAIL_MESSAGE =
  "This faculty member has no email address yet. Ask the administrator to add it.";

const TOPIC_LABEL =
  "Write your research topic or interest (for example Quantum, Agentic AI, AI in Medical).";

function formatDate(value) {
  if (!value) return "—";
  const normalized =
    value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function buildPreview(studentName, studentEmail, facultyName, topicNote) {
  const name = studentName || "Student";
  const topic = topicNote.trim();
  const subject = `Research Request from ${name} — ${topic}`;
  const body =
    `Dear ${facultyName},\n\n` +
    `I am ${name}, a student at your department. I am interested in research in the area of ` +
    `${topic}. I would like to request your guidance as a research supervisor.\n\n` +
    `Student\t${name} (${studentEmail})\n` +
    `Research area\t${topic}\n\n` +
    "Please let me know if you can guide me.\n\n" +
    "Regards,\n" +
    name;
  return { subject, body };
}

export default function ResearchRequestsPage() {
  const { user } = useAuth();
  const role = (user?.role || "student").trim().toLowerCase();
  const isStudent = role === "student" || role === "researcher";

  const [faculty, setFaculty] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(isStudent);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [facultyId, setFacultyId] = useState("");
  const [topicNote, setTopicNote] = useState("");

  const load = useCallback(() => {
    if (!isStudent) return;
    setLoading(true);
    Promise.all([researchRequestsApi.faculty(), researchRequestsApi.list()])
      .then(([list, rows]) => {
        setFaculty(list);
        setRequests(rows);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [isStudent]);

  useEffect(() => {
    load();
  }, [load]);

  const selected = faculty.find((item) => String(item.id) === String(facultyId));
  const missingEmail = Boolean(selected) && !selected.has_email;
  const cleanTopic = topicNote.trim();
  const canSend =
    Boolean(selected) && !missingEmail && cleanTopic.length > 0 && !submitting;
  const preview =
    selected && cleanTopic
      ? buildPreview(user?.full_name || "", user?.email || "", selected.name, cleanTopic)
      : null;

  const handleSend = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    if (!selected) {
      setError("Choose a faculty member from the list.");
      return;
    }
    if (missingEmail) {
      setError(NO_EMAIL_MESSAGE);
      return;
    }
    if (!cleanTopic) {
      setError("Please write your research topic or interest.");
      return;
    }
    if (cleanTopic.length > 300) {
      setError("The research topic must be 300 characters or less.");
      return;
    }
    setSubmitting(true);
    try {
      const created = await researchRequestsApi.create({
        faculty_id: selected.id,
        topic_note: cleanTopic,
      });
      setSuccess(`Research request sent to ${created.faculty_name || selected.name}.`);
      setFacultyId("");
      setTopicNote("");
      load();
    } catch (err) {
      setError(err.message);
      load();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#193452]">Research Request</h1>
        <p className="mt-1 text-sm text-[#738196]">
          Pick a faculty member from the directory and send a formal email about your research
          topic.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] p-4 text-sm text-[#991B1B]">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-xl border border-[#C6EBD9] bg-[#ECFDF5] p-4 text-sm text-[#166534]">
          {success}
        </div>
      )}

      {!isStudent ? (
        <div className="rounded-xl border border-[#E4EAF1] bg-white p-5 text-sm text-[#738196]">
          This page is for student accounts.
        </div>
      ) : (
        <>
          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <h2 className="text-base font-semibold text-[#193452]">New Research Request</h2>
            <form onSubmit={handleSend} className="mt-4 space-y-4">
              <div>
                <label htmlFor="research-faculty" className="block text-xs font-semibold text-[#243247]">
                  Faculty member
                </label>
                <select
                  id="research-faculty"
                  value={facultyId}
                  onChange={(event) => setFacultyId(event.target.value)}
                  disabled={loading}
                  className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247]"
                >
                  <option value="">{loading ? "Loading faculty..." : "Choose a faculty member"}</option>
                  {faculty.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
                </select>
                {selected && (
                  <div className="mt-2 rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] px-3 py-2 text-xs text-[#243247] space-y-1">
                    <div>Designation: {selected.designation || "—"}</div>
                    <div>Area of interest: {selected.area_of_interest || "—"}</div>
                  </div>
                )}
                {missingEmail && (
                  <div className="mt-2 rounded-lg border border-[#FDE68A] bg-[#FFFBEB] p-3 text-sm text-[#92400E]">
                    {NO_EMAIL_MESSAGE}
                  </div>
                )}
              </div>

              <div>
                <label htmlFor="research-topic" className="block text-xs font-semibold text-[#243247]">
                  {TOPIC_LABEL}
                </label>
                <textarea
                  id="research-topic"
                  rows={3}
                  maxLength={300}
                  required
                  value={topicNote}
                  onChange={(event) => setTopicNote(event.target.value)}
                  placeholder="e.g., Quantum, Agentic AI, AI in Medical"
                  className="mt-1.5 block w-full rounded-lg border border-[#CBD7E6] bg-[#F7F9FC] px-3 py-2 text-sm text-[#243247] placeholder:text-[#738196]"
                />
                <p className="mt-1 text-xs text-[#738196]">{topicNote.length}/300 characters</p>
              </div>

              {preview && (
                <div>
                  <div className="text-xs font-semibold text-[#243247]">Email preview</div>
                  <div className="mt-1.5 rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-3 text-sm text-[#243247] space-y-2">
                    <div className="text-xs text-[#738196]">Subject: {preview.subject}</div>
                    <pre className="whitespace-pre-wrap font-sans text-sm text-[#243247]">
                      {preview.body}
                    </pre>
                  </div>
                </div>
              )}

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={!canSend}
                  className="rounded-lg bg-[#376DB2] px-4 py-2 text-sm font-semibold text-white hover:bg-[#2C5A96] disabled:opacity-60 transition-colors"
                >
                  {submitting ? "Sending..." : "Send Request"}
                </button>
              </div>
            </form>
          </section>

          <section className="rounded-xl border border-[#E4EAF1] bg-white p-5">
            <h2 className="text-base font-semibold text-[#193452]">My Research Requests</h2>
            {loading ? (
              <p className="mt-4 text-sm text-[#738196]">Loading requests...</p>
            ) : requests.length === 0 ? (
              <div className="mt-4 rounded-lg border border-dashed border-[#CBD7E6] p-6 text-center text-sm text-[#738196]">
                No research requests yet.
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {requests.map((req) => (
                  <div key={req.id} className="rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] p-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0 space-y-1">
                        <div className="font-medium text-[#193452]">
                          {req.faculty_name || "—"}
                        </div>
                        <div className="text-xs text-[#738196]">
                          Research area: {req.topic_note}
                        </div>
                        {req.status === "failed" && (
                          <div className="text-xs text-[#991B1B]">
                            The email was not sent.
                          </div>
                        )}
                      </div>
                      <span
                        className={`inline-block shrink-0 rounded border px-2.5 py-1 text-xs font-medium ${
                          req.status === "sent"
                            ? "bg-[#ECFDF5] text-[#166534] border-[#C6EBD9]"
                            : "bg-[#FEF2F2] text-[#991B1B] border-[#FECACA]"
                        }`}
                      >
                        {req.status === "sent" ? "Sent" : "Failed"}
                      </span>
                    </div>
                    <div className="mt-2 text-xs text-[#738196]">
                      {req.sent_at
                        ? `Sent: ${formatDate(req.sent_at)}`
                        : `Tried: ${formatDate(req.created_at)}`}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
