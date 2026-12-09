import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router';

import { useAuth } from '../features/auth/useAuth';
import LoginPage from '../features/auth/LoginPage';
import RegisterPage from '../features/auth/RegisterPage';
import CreateOrganizationPage from '../features/organizations/CreateOrganizationPage';
import OrganizationsPage from '../features/organizations/OrganizationsPage';
import OrganizationMembersPage from '../features/organizations/OrganizationMembersPage';
import DashboardPage from '../features/dashboard/DashboardPage';
import ProjectsPage from '../features/projects/ProjectsPage';
import ProjectDetailsPage from '../features/projects/ProjectDetailsPage';
import TasksPage from '../features/tasks/TasksPage';
import SettingsPage from '../features/settings/SettingsPage';
import ThemeToggle from '../features/theme/ThemeToggle';

function PlaceholderPage({ title }) {
  return (
    <main>
      <h1>{title}</h1>
      <p>WorkSphere page is under development.</p>
    </main>
  );
}

function ProtectedRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <p>Checking your session...</p>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}

function PlatformAdminRoute({ children }) {
  const { user } = useAuth();

  if (!user?.is_platform_admin) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
}

function PublicRoute({ children }) {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <p>Checking your session...</p>;
  }

  if (isAuthenticated) {
    const destination = location.state?.from?.pathname || '/dashboard';

    return <Navigate to={destination} replace />;
  }

  return children;
}

export default function AppRouter() {
  return (
    <BrowserRouter>
      <ThemeToggle />
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />

        <Route
          path="/login"
          element={
            <PublicRoute>
              <LoginPage />
            </PublicRoute>
          }
        />

        <Route
          path="/register"
          element={
            <PublicRoute>
              <RegisterPage />
            </PublicRoute>
          }
        />

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/projects"
          element={
            <ProtectedRoute>
              <ProjectsPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/tasks"
          element={
            <ProtectedRoute>
              <TasksPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <SettingsPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/organizations"
          element={
            <ProtectedRoute>
              <PlatformAdminRoute>
                <OrganizationsPage />
              </PlatformAdminRoute>
            </ProtectedRoute>
          }
        />
        <Route
          path="/organizations/new"
          element={
            <ProtectedRoute>
              <PlatformAdminRoute>
                <CreateOrganizationPage />
              </PlatformAdminRoute>
            </ProtectedRoute>
          }
        />

        <Route
          path="/organization/members"
          element={
            <ProtectedRoute>
              <OrganizationMembersPage />
            </ProtectedRoute>
          }
        />

        <Route path="*" element={<PlaceholderPage title="Page not found" />} />
        <Route
          path="/projects/:projectId"
          element={
            <ProtectedRoute>
              <ProjectDetailsPage />
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}
