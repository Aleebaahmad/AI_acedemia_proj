import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import AdminPage from "./pages/AdminPage";
import ApprovalsPage from "./pages/ApprovalsPage";
import AssistantPage from "./pages/AssistantPage";
import {
  AuthCallbackPage,
  FacultyRegisterPage,
  FacultyRequestPage,
  ForgotPasswordPage,
  LoginPage,
  RegisterPage,
  ResetPasswordPage,
} from "./pages/AuthPages";
import FacultyRequestsPage from "./pages/FacultyRequestsPage";
import BatchPage from "./pages/BatchPage";
import DashboardPage from "./pages/DashboardPage";
import DecisionHistoryPage from "./pages/DecisionHistoryPage";
import DuplicationDetectorPage from "./pages/DuplicationDetectorPage";
import FacultyAnalyticsPage from "./pages/FacultyAnalyticsPage";
import FacultyDashboardPage from "./pages/FacultyDashboardPage";
import FacultyDirectoryPage from "./pages/FacultyDirectoryPage";
import FacultyStudentsPage from "./pages/FacultyStudentsPage";
import FypFacultyPage from "./pages/FypFacultyPage";
import HomePage from "./pages/HomePage";
import InvoiceActionPage from "./pages/InvoiceActionPage";
import InvoicesPage from "./pages/InvoicesPage";
import NotificationsPage from "./pages/NotificationsPage";
import NoveltyCheckerPage from "./pages/NoveltyCheckerPage";
import PortfolioPage from "./pages/PortfolioPage";
import ProjectDetailPage from "./pages/ProjectDetailPage";
import ProjectsPage from "./pages/ProjectsPage";
import ProposalReviewsPage from "./pages/ProposalReviewsPage";
import ReportsPage from "./pages/ReportsPage";
import ResearchRequestsPage from "./pages/ResearchRequestsPage";
import RepositoryPage from "./pages/RepositoryPage";
import ResearchGapPage from "./pages/ResearchGapPage";
import SettingsPage from "./pages/SettingsPage";
import SupervisionWorkspacePage from "./pages/SupervisionWorkspacePage";
import SupervisorRequestsPage from "./pages/SupervisorRequestsPage";

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Landing & Authentication */}
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/faculty-register" element={<FacultyRegisterPage />} />
          <Route path="/faculty-request" element={<FacultyRequestPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/auth/callback" element={<AuthCallbackPage />} />
          <Route path="/invoice-action/:token" element={<InvoiceActionPage />} />
          <Route path="/approval-action/:token" element={<InvoiceActionPage />} />

          {/* Authenticated Workspace */}
          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            {/* Student Portal */}
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/projects" element={<ProjectsPage />} />
            <Route path="/projects/:id" element={<ProjectDetailPage />} />
            <Route path="/novelty-checker" element={<NoveltyCheckerPage />} />
            <Route path="/duplication-detector" element={<DuplicationDetectorPage />} />
            <Route path="/repository" element={<RepositoryPage />} />
            <Route path="/fyp-faculty" element={<FypFacultyPage />} />
            <Route path="/research-gaps" element={<ResearchGapPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/invoices" element={<InvoicesPage />} />
            <Route path="/fyp-supervisor-request" element={<SupervisorRequestsPage />} />
            <Route path="/research-requests" element={<ResearchRequestsPage />} />
            <Route path="/notifications" element={<NotificationsPage />} />
            <Route path="/portfolio" element={<PortfolioPage />} />
            <Route path="/settings" element={<SettingsPage />} />

            {/* Legacy redirects so old bookmarks keep working */}
            <Route path="/supervisor-requests" element={<Navigate to="/fyp-supervisor-request" replace />} />
            <Route path="/analyze" element={<Navigate to="/novelty-checker" replace />} />
            <Route path="/papers" element={<Navigate to="/duplication-detector" replace />} />

            {/* Faculty Portal (RBAC-enforced) */}
            <Route
              path="/faculty/dashboard"
              element={
                <ProtectedRoute requireFaculty>
                  <FacultyDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/requests"
              element={
                <ProtectedRoute requireFaculty>
                  <FacultyRequestsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/reviews"
              element={
                <ProtectedRoute requireFaculty>
                  <ProposalReviewsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/students"
              element={
                <ProtectedRoute requireFaculty>
                  <FacultyStudentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/progress"
              element={
                <ProtectedRoute requireFaculty>
                  <FacultyStudentsPage progressMode />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/supervision"
              element={
                <ProtectedRoute requireFaculty>
                  <SupervisionWorkspacePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/analytics"
              element={
                <ProtectedRoute requireFaculty>
                  <FacultyAnalyticsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/decisions"
              element={
                <ProtectedRoute requireFaculty>
                  <DecisionHistoryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/faculty/directory"
              element={<FacultyDirectoryPage />}
            />
            <Route
              path="/approvals"
              element={
                <ProtectedRoute requireFaculty>
                  <ApprovalsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/batch"
              element={
                <ProtectedRoute requireDept>
                  <BatchPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin"
              element={
                <ProtectedRoute requireAdmin>
                  <AdminPage />
                </ProtectedRoute>
              }
            />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
