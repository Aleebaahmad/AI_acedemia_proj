import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { IconBell } from "../components/Icons";
import { ErrorNotification, SuccessNotification } from "../components/Notifications";
import { notificationsApi } from "../services/api";

export default function NotificationsPage() {
  const [items, setItems] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const load = () => {
    setLoading(true);
    notificationsApi
      .list()
      .then((res) => {
        setItems(res.items || []);
        setUnreadCount(res.unread_count || 0);
        setError("");
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id) => {
    await notificationsApi.markRead(id).catch(() => {});
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    setUnreadCount((c) => Math.max(0, c - 1));
  };

  const markAll = async () => {
    await notificationsApi.markAllRead().catch((err) => setError(err.message));
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    setUnreadCount(0);
    setSuccess("All notifications marked as read.");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#193452]">Notifications</h1>
          <p className="mt-1 text-sm text-[#738196]">
            {unreadCount > 0 ? `${unreadCount} unread notification(s)` : "You are all caught up."}
          </p>
        </div>
        {unreadCount > 0 && (
          <button type="button" onClick={markAll} className="iq-btn-secondary">
            Mark all as read
          </button>
        )}
      </div>

      {error && <ErrorNotification message={error} onClose={() => setError("")} />}
      {success && <SuccessNotification message={success} onClose={() => setSuccess("")} />}

      {loading ? (
        <div className="iq-card p-8 text-center text-sm text-[#738196]">Loading notifications...</div>
      ) : items.length === 0 ? (
        <div className="iq-card p-10 text-center space-y-2">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-[#F7F9FC] border border-[#E4EAF1] text-[#738196]">
            <IconBell className="h-5 w-5" />
          </div>
          <div className="text-sm font-semibold text-[#193452]">No notifications yet</div>
          <p className="text-xs text-[#738196]">Updates on proposal reviews, analyses, and supervision notes appear here.</p>
        </div>
      ) : (
        <div className="iq-card divide-y divide-[#E4EAF1] overflow-hidden">
          {items.map((n) => (
            <div
              key={n.id}
              className={`p-4 flex flex-wrap items-start justify-between gap-3 ${
                n.is_read ? "bg-white" : "bg-[#EEF4FB]/50"
              }`}
            >
              <div className="space-y-1 min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  {!n.is_read && <span className="h-2 w-2 rounded-full bg-[#376DB2]" />}
                  <span className="text-sm font-semibold text-[#193452]">{n.title}</span>
                </div>
                <p className="text-xs text-[#5B6B82]">{n.message}</p>
                <div className="text-[11px] text-[#9AA6B8]">
                  {n.category} &middot; {n.created_at ? new Date(n.created_at).toLocaleString() : ""}
                </div>
              </div>
              <div className="flex items-center gap-2 text-xs">
                {n.link && (
                  <Link to={n.link} onClick={() => !n.is_read && markRead(n.id)} className="font-semibold text-[#376DB2] hover:underline">
                    Open
                  </Link>
                )}
                {!n.is_read && (
                  <button type="button" onClick={() => markRead(n.id)} className="iq-btn-secondary py-1 px-2.5 text-xs">
                    Mark read
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
