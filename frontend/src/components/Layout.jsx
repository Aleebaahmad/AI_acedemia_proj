import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { approvalsApi, notificationsApi } from "../services/api";
import {
  IconArchive,
  IconAward,
  IconBarChart,
  IconBell,
  IconBook,
  IconBot,
  IconClipboard,
  IconClose,
  IconCompass,
  IconCopyCheck,
  IconDashboard,
  IconFileText,
  IconFolder,
  IconHistory,
  IconLayers,
  IconLogOut,
  IconMenu,
  IconMessage,
  IconReceipt,
  IconSettings,
  IconShield,
  IconSparkle,
  IconUserCheck,
  IconUsers,
  LogoMark,
} from "./Icons";
import { ConfirmationModal } from "./Modal";
import { isAdminUser, isDeptManager, isFacultyUser } from "./ProtectedRoute";

const STUDENT_NAV = [
  { group: "Workspace", items: [
    { to: "/dashboard", label: "Overview", icon: IconDashboard },
    { to: "/projects", label: "My FYPs", icon: IconFolder },
    { to: "/novelty-checker", label: "FYP Novelty Checker", icon: IconSparkle },
    { to: "/duplication-detector", label: "Research Duplication Detector", icon: IconCopyCheck },
  ]},
  { group: "Discovery & AI", items: [
    { to: "/repository", label: "Previous FYP Repository", icon: IconArchive },
    { to: "/research-gaps", label: "Research Gap Explorer", icon: IconCompass },
    { to: "/assistant", label: "AI Research Assistant", icon: IconBot },
  ]},
  { group: "Academic Records", items: [
    { to: "/reports", label: "My Reports", icon: IconFileText },
    { to: "/feedback", label: "Student Voice", icon: IconMessage },
    { to: "/fyp-supervisor-request", label: "FYP Supervisor Request", icon: IconUserCheck },
    { to: "/research-requests", label: "Research Request", icon: IconBook },
    { to: "/invoices", label: "Student Invoices", icon: IconReceipt },
  ]},
  { group: "Account", items: [
    { to: "/notifications", label: "Notifications", icon: IconBell },
    { to: "/portfolio", label: "My Portfolio", icon: IconAward },
    { to: "/settings", label: "Settings", icon: IconSettings },
  ]},
];

function buildFacultyNav(user) {
  const dept = isDeptManager(user);
  const admin = isAdminUser(user);
  return [
    { group: "Overview", items: [
      { to: "/faculty/dashboard", label: "Overview", icon: IconDashboard },
      { to: "/faculty/reviews", label: "Proposal Reviews", icon: IconClipboard },
      { to: "/faculty/students", label: "My Students", icon: IconUsers },
      { to: "/faculty/supervision", label: "Supervision Workspace", icon: IconBook },
      { to: "/faculty/progress", label: "Project Progress", icon: IconLayers },
    ]},
    { group: "Intelligence & Voice", items: [
      ...(dept ? [{ to: "/batch", label: "Department Duplication Monitor", icon: IconCopyCheck }] : []),
      { to: "/faculty/analytics", label: "Research Analytics", icon: IconBarChart },
      ...(dept ? [{ to: "/feedback", label: "Student Voice Intelligence", icon: IconMessage }] : []),
      { to: "/reports", label: "Reports", icon: IconFileText },
    ]},
    { group: "Administration", items: [
      { to: "/approvals", label: "Invoice & Request Approvals", icon: IconReceipt },
      { to: "/faculty/decisions", label: "Decision History", icon: IconHistory },
      { to: "/faculty/directory", label: "Faculty Directory", icon: IconUsers },
      ...(admin ? [{ to: "/admin", label: "Users & Roles", icon: IconShield }] : []),
    ]},
    { group: "Account", items: [
      { to: "/notifications", label: "Notifications", icon: IconBell },
      { to: "/settings", label: "Settings", icon: IconSettings },
    ]},
  ];
}

function getInitials(name) {
  if (!name) return "AQ";
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join("");
}

function formatRoleLabel(role) {
  if (!role) return "Student";
  return role.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function Layout() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [logoutConfirmOpen, setLogoutConfirmOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [urgentWaiting, setUrgentWaiting] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();

  const faculty = isFacultyUser(user);
  const rawRole = (user?.role || "").trim().toLowerCase();
  const approverOnly = rawRole === "hod" || rawRole === "instructor";
  const approverNav = [
    { group: "Approvals", items: [
      { to: "/faculty/dashboard", label: "Dashboard", icon: IconDashboard },
      { to: "/approvals", label: "Approval Requests", icon: IconReceipt },
    ]},
  ];
  const navGroups = approverOnly ? approverNav : faculty ? buildFacultyNav(user) : STUDENT_NAV;

  useEffect(() => {
    let active = true;
    notificationsApi
      .list()
      .then((res) => {
        if (active) setUnreadCount(res?.unread_count || 0);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [location.pathname]);

  useEffect(() => {
    if (!approverOnly) {
      setUrgentWaiting(0);
      return undefined;
    }
    let active = true;
    approvalsApi
      .counts()
      .then((res) => {
        if (active) setUrgentWaiting(res?.urgent_waiting || 0);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [approverOnly, location.pathname]);

  const activeTitle = (() => {
    for (const g of navGroups) {
      const found = g.items.find((item) => location.pathname === item.to || location.pathname.startsWith(item.to + "/"));
      if (found) return found.label;
    }
    return faculty ? "Faculty Portal" : "Student Portal";
  })();

  const handleLogout = () => {
    setLogoutConfirmOpen(false);
    logout();
    navigate("/login");
  };

  const renderSidebarContent = () => (
    <div className="flex h-full flex-col justify-between">
      <div className="space-y-5 overflow-y-auto px-3.5 py-4">
        {/* Brand */}
        <NavLink
          to={faculty ? "/faculty/dashboard" : "/dashboard"}
          onClick={() => setMobileOpen(false)}
          className="flex items-center gap-2.5 px-2 py-1"
        >
          <LogoMark className="h-8 w-8 shrink-0" />
          <div className="min-w-0">
            <div className="text-base font-bold tracking-tight text-[#193452]">AcademiaIQ</div>
            <div className="text-[11px] font-medium text-[#268B80]">
              {faculty ? "Faculty Portal" : "Student Portal"}
            </div>
          </div>
        </NavLink>

        {/* Nav Groups */}
        <nav className="space-y-4" aria-label="Primary Navigation">
          {navGroups.map((group) => (
            <div key={group.group} className="space-y-0.5">
              <div className="px-2.5 pb-1 text-[10px] font-semibold uppercase tracking-wider text-[#9AA6B8]">
                {group.group}
              </div>
              {group.items.map((item) => {
                const IconComp = item.icon;
                const isNotif = item.to === "/notifications";
                const isApprovals = item.to === "/approvals";
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center justify-between gap-2 rounded-[10px] px-2.5 py-2 text-[13px] font-medium transition-colors ${
                        isActive
                          ? "bg-[#EEF4FB] text-[#193452] font-semibold"
                          : "text-[#5B6B82] hover:bg-[#F7F9FC] hover:text-[#193452]"
                      }`
                    }
                  >
                    {({ isActive }) => (
                      <>
                        <span className="flex items-center gap-2.5 min-w-0">
                          <IconComp
                            className={`h-4 w-4 shrink-0 ${
                              isActive ? "text-[#376DB2]" : "text-[#738196]"
                            }`}
                          />
                          <span className="truncate">{item.label}</span>
                        </span>
                        {isNotif && unreadCount > 0 && (
                          <span className="rounded-full bg-[#376DB2] px-1.5 py-0.5 text-[10px] font-bold text-white leading-none">
                            {unreadCount > 99 ? "99+" : unreadCount}
                          </span>
                        )}
                        {isApprovals && urgentWaiting > 0 && (
                          <span
                            className="rounded-full bg-[#B91C1C] px-1.5 py-0.5 text-[10px] font-bold text-white leading-none"
                            title="Urgent requests waiting for you"
                          >
                            {urgentWaiting > 99 ? "99+" : urgentWaiting}
                          </span>
                        )}
                      </>
                    )}
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>
      </div>

      {/* User Footer */}
      <div className="border-t border-[#E4EAF1] p-3.5 space-y-2.5">
        <div className="flex items-center gap-2.5 rounded-xl bg-[#F7F9FC] border border-[#E4EAF1] px-2.5 py-2">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#193452] text-xs font-bold text-white">
            {getInitials(user?.full_name)}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-xs font-semibold text-[#193452]">{user?.full_name}</div>
            <div className="truncate text-[11px] text-[#738196]">{formatRoleLabel(user?.role)}</div>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setLogoutConfirmOpen(true)}
          className="flex w-full items-center justify-center gap-2 rounded-[10px] border border-[#E4EAF1] bg-white px-3 py-2 text-xs font-semibold text-[#5B6B82] hover:bg-[#FEF2F2] hover:text-[#B91C1C] hover:border-[#FECACA] transition-colors cursor-pointer"
        >
          <IconLogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#F7F9FC] text-[#243247] flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 border-r border-[#E4EAF1] bg-white sticky top-0 h-screen">
        {renderSidebarContent()}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-[#193452]/40 backdrop-blur-[2px]"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-72 max-w-[85vw] bg-white border-r border-[#E4EAF1] h-full shadow-2xl">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              aria-label="Close navigation"
              className="absolute right-3 top-3 rounded-lg p-1.5 text-[#738196] hover:bg-[#F7F9FC] hover:text-[#193452]"
            >
              <IconClose className="h-5 w-5" />
            </button>
            {renderSidebarContent()}
          </aside>
        </div>
      )}

      {/* Main Workspace */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Topbar */}
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-[#E4EAF1] bg-white/95 backdrop-blur px-4 sm:px-6 lg:px-8 h-16">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
              className="lg:hidden rounded-lg border border-[#E4EAF1] p-2 text-[#193452] hover:bg-[#F7F9FC]"
            >
              <IconMenu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-[#193452]">{activeTitle}</div>
              <div className="hidden sm:block text-[11px] text-[#738196]">
                {faculty ? "Evaluate · Monitor · Improve" : "Discover · Develop · Improve"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <NavLink
              to={faculty ? "/faculty/reviews" : "/novelty-checker"}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-[#E4EAF1] bg-[#F7F9FC] px-3 py-1.5 text-xs font-semibold text-[#193452] hover:border-[#376DB2] hover:text-[#376DB2] transition-colors"
            >
              {faculty ? (
                <>
                  <IconClipboard className="h-3.5 w-3.5" />
                  Review Proposals
                </>
              ) : (
                <>
                  <IconSparkle className="h-3.5 w-3.5 text-[#268B80]" />
                  Check Novelty
                </>
              )}
            </NavLink>
            <NavLink
              to="/notifications"
              aria-label="Notifications"
              className="relative rounded-lg border border-[#E4EAF1] bg-white p-2 text-[#5B6B82] hover:bg-[#F7F9FC] hover:text-[#193452] transition-colors"
            >
              <IconBell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#376DB2] px-1 text-[10px] font-bold text-white">
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              )}
            </NavLink>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-6xl">
            <Outlet />
          </div>
        </main>
      </div>

      <ConfirmationModal
        open={logoutConfirmOpen}
        title="Confirm sign out"
        description="End your current AcademiaIQ session and return to the sign-in screen?"
        confirmLabel="Sign Out"
        cancelLabel="Cancel"
        tone="danger"
        onConfirm={handleLogout}
        onCancel={() => setLogoutConfirmOpen(false)}
      />
    </div>
  );
}
