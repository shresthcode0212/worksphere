import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import AppRouter from './AppRouter';
import { AuthProvider } from '../features/auth/AuthContext';
import { ThemeProvider } from '../features/theme/ThemeContext';

const { loginMock, registerMock, logoutMock, refreshTokensMock } = vi.hoisted(() => ({
  loginMock: vi.fn(),
  registerMock: vi.fn(),
  logoutMock: vi.fn(),
  refreshTokensMock: vi.fn(),
}));

vi.mock('../services/auth', () => ({
  login: loginMock,
  register: registerMock,
  logout: logoutMock,
  refreshTokens: refreshTokensMock,
}));

const mockAuthResponse = {
  access_token: 'test-access-token',
  token_type: 'bearer',
  user: {
    id: 'user-123',
    full_name: 'Test User',
    email: 'test@example.com',
  },
};

function renderApp(initialPath) {
  window.history.pushState({}, '', initialPath);

  return render(
    <ThemeProvider>
      <AuthProvider>
        <AppRouter />
      </AuthProvider>
    </ThemeProvider>
  );
}

describe('AppRouter authentication', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    refreshTokensMock.mockRejectedValue(new Error('No active session'));
  });

  it('redirects unauthenticated users to login', async () => {
    renderApp('/projects');

    expect(
      await screen.findByRole('heading', {
        name: 'Welcome back',
      })
    ).toBeInTheDocument();
  });

  it('returns users to their requested page after login', async () => {
    loginMock.mockResolvedValue(mockAuthResponse);

    renderApp('/projects');

    await screen.findByRole('heading', {
      name: 'Welcome back',
    });

    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'test@example.com' },
    });

    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: 'TestPassword123!' },
    });

    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(
      await screen.findByRole('heading', {
        name: 'Projects',
      })
    ).toBeInTheDocument();

    expect(loginMock).toHaveBeenCalledWith({
      email: 'test@example.com',
      password: 'TestPassword123!',
    });
  });

  it('redirects authenticated users away from login', async () => {
    refreshTokensMock.mockResolvedValue(mockAuthResponse);

    renderApp('/login');

    expect(
      await screen.findByRole('heading', {
        name: 'Good day, Test.',
      })
    ).toBeInTheDocument();
  });
});
