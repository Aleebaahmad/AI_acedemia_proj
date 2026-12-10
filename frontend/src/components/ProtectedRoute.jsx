import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { SessionExpiredModal } from "./Modal";

export default function ProtectedRoute({ children }) {
  const { user, loading, sessionExpired, acknowledgeSessionExpired } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-200 flex items-center justify-center">
        <div className="rounded-xl border border-slate-800 bg-slate-900 px-6 py-4 text-sm">
          Verifying researcher session...
        </div>
      </div>
    );
  }

  if (!user) {
    if (sessionExpired) {
      return (
        <>
          <SessionExpiredModal
            open
            onSignIn={() => {
              acknowledgeSessionExpired();
              window.location.assign("/login");
            }}
          />
        </>
      );
    }
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return children;
}
