import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import AppRouter from '../../app/AppRouter';
import { AuthProvider } from '../auth/AuthContext';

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
    <AuthProvider>
      <AppRouter />
    </AuthProvider>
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

    expect(screen.getByRole('link', { name: /Members/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Projects/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Tasks/ })).toBeInTheDocument();

    expect(screen.queryByRole('link', { name: /All organizations/ })).not.toBeInTheDocument();

    expect(screen.queryByRole('link', { name: /Create organization/ })).not.toBeInTheDocument();
  });
});
