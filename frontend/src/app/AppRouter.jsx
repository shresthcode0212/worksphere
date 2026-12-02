
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from 'react-router';

import { useAuth } from '../features/auth/useAuth';
import LoginPage from '../features/auth/LoginPage';
import RegisterPage from '../features/auth/RegisterPage';
import CreateOrganizationPage from '../features/organizations/CreateOrganizationPage';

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
    return (
      <Navigate
        to="/login"
        state={{ from: location }}
        replace
      />
    );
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
      <Routes>
        <Route
          path="/"
          element={<Navigate to="/dashboard" replace />}
        />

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
              <PlaceholderPage title="Dashboard" />
            </ProtectedRoute>
          }
        />

        <Route
          path="/projects"
          element={
            <ProtectedRoute>
              <PlaceholderPage title="Projects" />
            </ProtectedRoute>
          }
        />

        <Route
          path="/tasks"
          element={
            <ProtectedRoute>
              <PlaceholderPage title="Tasks" />
            </ProtectedRoute>
          }
        />

        <Route
          path="/settings"
          element={
            <ProtectedRoute>
              <PlaceholderPage title="Settings" />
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
          path="*"
          element={<PlaceholderPage title="Page not found" />}
        />
      </Routes>
    </BrowserRouter>
  );
}
