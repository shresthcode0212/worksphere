import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import AppRouter from '../../app/AppRouter';
import { AuthProvider } from '../auth/AuthContext';
import { ThemeProvider } from '../theme/ThemeContext';

const { refreshTokensMock, getDashboardDataMock } = vi.hoisted(() => ({
  refreshTokensMock: vi.fn(),
  getDashboardDataMock: vi.fn(),
}));

vi.mock('../../services/auth', () => ({
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  refreshTokens: refreshTokensMock,
}));

vi.mock('../../services/dashboard', () => ({
  getDashboardData: getDashboardDataMock,
}));

function createAuthResponse(isPlatformAdmin) {
  return {
    access_token: 'test-access-token',
    token_type: 'bearer',
    user: {
      id: 'user-123',
      full_name: 'Test User',
      email: 'test@example.com',
      is_active: true,
      is_platform_admin: isPlatformAdmin,
    },
  };
}

function renderDashboard() {
  window.history.pushState({}, '', '/dashboard');

  return render(
    <ThemeProvider>
      <AuthProvider>
        <AppRouter />
      </AuthProvider>
    </ThemeProvider>
  );
}

describe('Dashboard navigation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('shows platform administration links and hides workspace links when a platform admin has no organization', async () => {
    refreshTokensMock.mockResolvedValue(createAuthResponse(true));

    const error = new Error('An active organization membership is required.');
    error.status = 403;
    getDashboardDataMock.mockRejectedValue(error);

    renderDashboard();

    expect(
      await screen.findByRole('heading', {
        name: 'No organization workspace yet',
      })
    ).toBeInTheDocument();

    expect(screen.getByRole('link', { name: /All organizations/ })).toBeInTheDocument();

    expect(screen.getByRole('link', { name: /Create organization/ })).toBeInTheDocument();

    expect(screen.queryByRole('link', { name: /Members/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Projects/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Tasks/ })).not.toBeInTheDocument();
  });

  it('shows workspace links and hides platform administration links for a regular organization member', async () => {
    refreshTokensMock.mockResolvedValue(createAuthResponse(false));
    getDashboardDataMock.mockResolvedValue({ projects: [], tasks: [] });

    renderDashboard();

    expect(await screen.findByRole('heading', { name: 'Good day, Test.' })).toBeInTheDocument();

    expect(screen.getAllByRole('link', { name: /Members/ }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole('link', { name: /Projects/ }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole('link', { name: /Tasks/ }).length).toBeGreaterThan(0);

    expect(screen.queryByRole('link', { name: /All organizations/ })).not.toBeInTheDocument();

    expect(screen.queryByRole('link', { name: /Create organization/ })).not.toBeInTheDocument();
  });

  it('displays recent activity records', async () => {
    refreshTokensMock.mockResolvedValue(createAuthResponse(false));

    getDashboardDataMock.mockResolvedValue({
      projects: [],
      tasks: [],
      activity: [
        {
          id: 'activity-123',
          actor_id: 'user-123',
          actor_name: 'Test User',
          action: 'task.completed',
          resource_type: 'task',
          resource_id: 'task-123',
          details: {
            task_title: 'Fix dashboard activity',
          },
          created_at: '2026-12-09T10:30:00Z',
        },
      ],
    });

    renderDashboard();

    expect(await screen.findByRole('heading', { name: 'Recent activity' })).toBeInTheDocument();

    expect(screen.getByText('Test User task completed')).toBeInTheDocument();
    expect(screen.getByText('Fix dashboard activity')).toBeInTheDocument();
  });

  it('displays an empty state when there is no recent activity', async () => {
    refreshTokensMock.mockResolvedValue(createAuthResponse(false));

    getDashboardDataMock.mockResolvedValue({
      projects: [],
      tasks: [],
      activity: [],
    });

    renderDashboard();

    expect(await screen.findByText('No activity recorded yet.')).toBeInTheDocument();
  });
});
