import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { SessionExpiredModal } from "./Modal";

const FACULTY_ROLES = new Set([
  "supervisor",
  "co_supervisor",
  "hod",
  "instructor",
  "teacher",
  "coordinator",
  "fyp_coordinator",
  "administrator",
  "admin",
]);

export function getEffectiveRoles(user) {
  const roles = new Set();
  if (user?.role) roles.add(String(user.role).trim().toLowerCase());
  if (Array.isArray(user?.secondary_roles)) {
    user.secondary_roles.forEach((r) => {
      if (r) roles.add(String(r).trim().toLowerCase());
    });
  }
  return roles;
}

export function isFacultyUser(user) {
  const roles = getEffectiveRoles(user);
  for (const r of roles) {
    if (FACULTY_ROLES.has(r)) return true;
  }
  return false;
}

export function isDeptManager(user) {
  const roles = getEffectiveRoles(user);
  return (
    roles.has("coordinator") ||
    roles.has("fyp_coordinator") ||
    roles.has("hod") ||
    roles.has("administrator") ||
    roles.has("admin")
  );
}

export function isAdminUser(user) {
  const roles = getEffectiveRoles(user);
  return roles.has("administrator") || roles.has("admin");
}

export default function ProtectedRoute({ children, requireFaculty = false, requireDept = false, requireAdmin = false }) {
  const { user, loading, sessionExpired, acknowledgeSessionExpired } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-[#F7F9FC] text-[#243247] flex items-center justify-center">
        <div className="iq-card flex items-center gap-3 px-6 py-4 text-sm font-medium">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-[#E4EAF1] border-t-[#376DB2]" />
          Verifying AcademiaIQ session...
        </div>
      </div>
    );
  }

  if (!user) {
    if (sessionExpired) {
      return (
        <SessionExpiredModal
          open
          onSignIn={() => {
            acknowledgeSessionExpired();
            window.location.assign("/login");
          }}
        />
      );
    }
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (requireAdmin && !isAdminUser(user)) {
    return <Navigate to={isFacultyUser(user) ? "/faculty/dashboard" : "/dashboard"} replace />;
  }
  if (requireDept && !isDeptManager(user)) {
    return <Navigate to={isFacultyUser(user) ? "/faculty/dashboard" : "/dashboard"} replace />;
  }
  if (requireFaculty && !isFacultyUser(user)) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}
