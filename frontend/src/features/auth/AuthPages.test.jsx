
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router';

import LoginPage from './LoginPage';
import RegisterPage from './RegisterPage';
import { AuthProvider } from './AuthContext';
import { useAuth } from './useAuth';

const {
  loginMock,
  registerMock,
  logoutMock,
  refreshTokensMock,
} = vi.hoisted(() => ({
  loginMock: vi.fn(),
  registerMock: vi.fn(),
  logoutMock: vi.fn(),
  refreshTokensMock: vi.fn(),
}));

vi.mock('../../services/auth', () => ({
  login: loginMock,
  register: registerMock,
  logout: logoutMock,
  refreshTokens: refreshTokensMock,
}));

const mockUser = {
  id: 'user-123',
  full_name: 'Test User',
  email: 'test@example.com',
};

const mockAuthResponse = {
  access_token: 'test-access-token',
  token_type: 'bearer',
  user: mockUser,
};

function renderAuthPage(initialRoute) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialRoute]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/dashboard" element={<h1>Dashboard</h1>} />
        </Routes>
      </MemoryRouter>
    </AuthProvider>,
  );
}

function AuthStateProbe() {
  const { user, accessToken, isAuthenticated, login, logout } = useAuth();

  return (
    <div>
      <p data-testid="auth-status">
        {isAuthenticated ? 'Authenticated' : 'Not authenticated'}
      </p>

      <p data-testid="auth-user">{user?.email || 'No user'}</p>

      <p data-testid="auth-token">{accessToken || 'No token'}</p>

      <button
        onClick={() =>
          login({ email: 'test@example.com', password: 'password' })
        }
      >
        Test login
      </button>

      <button onClick={logout}>Test logout</button>
    </div>
  );
}

describe('Authentication pages', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    refreshTokensMock.mockRejectedValue(
      new Error('No active session'),
    );
  });

  describe('Login page', () => {
    it('renders the login form', () => {
      renderAuthPage('/login');

      expect(
        screen.getByRole('heading', { name: 'Welcome back' }),
      ).toBeInTheDocument();

      expect(screen.getByLabelText('Email address')).toBeRequired();
      expect(screen.getByLabelText('Password')).toBeRequired();

      expect(
        screen.getByRole('button', { name: 'Sign in' }),
      ).toBeInTheDocument();
    });

    it('logs in successfully and navigates to dashboard', async () => {
      loginMock.mockResolvedValue(mockAuthResponse);

      renderAuthPage('/login');

      fireEvent.change(screen.getByLabelText('Email address'), {
        target: { value: 'test@example.com' },
      });

      fireEvent.change(screen.getByLabelText('Password'), {
        target: { value: 'password123' },
      });

      fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(loginMock).toHaveBeenCalledWith({
          email: 'test@example.com',
          password: 'password123',
        });
      });

      expect(
        await screen.findByRole('heading', { name: 'Dashboard' }),
      ).toBeInTheDocument();
    });

    it('displays an error when login fails', async () => {
      loginMock.mockRejectedValue(
        new Error('Invalid email or password.'),
      );

      renderAuthPage('/login');

      fireEvent.change(screen.getByLabelText('Email address'), {
        target: { value: 'wrong@example.com' },
      });

      fireEvent.change(screen.getByLabelText('Password'), {
        target: { value: 'wrongpassword' },
      });

      fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Invalid email or password.',
      );
    });
  });

  describe('Registration page', () => {
    it('renders the registration form', () => {
      renderAuthPage('/register');

      expect(
        screen.getByRole('heading', { name: 'Create your account' }),
      ).toBeInTheDocument();

      expect(screen.getByLabelText('Full name')).toBeRequired();
      expect(screen.getByLabelText('Email address')).toBeRequired();
      expect(screen.getByLabelText('Password')).toBeRequired();
      expect(screen.getByLabelText('Confirm password')).toBeRequired();
    });

    it('rejects registration when passwords do not match', async () => {
      renderAuthPage('/register');

      fireEvent.change(screen.getByLabelText('Full name'), {
        target: { value: 'Test User' },
      });

      fireEvent.change(screen.getByLabelText('Email address'), {
        target: { value: 'test@example.com' },
      });

      fireEvent.change(screen.getByLabelText('Password'), {
        target: { value: 'password12345' },
      });

      fireEvent.change(screen.getByLabelText('Confirm password'), {
        target: { value: 'different12345' },
      });

      fireEvent.click(
        screen.getByRole('button', { name: 'Create account' }),
      );

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Passwords do not match.',
      );

      expect(registerMock).not.toHaveBeenCalled();
    });

    it('registers successfully and navigates to dashboard', async () => {
      registerMock.mockResolvedValue(mockAuthResponse);

      renderAuthPage('/register');

      fireEvent.change(screen.getByLabelText('Full name'), {
        target: { value: 'Test User' },
      });

      fireEvent.change(screen.getByLabelText('Email address'), {
        target: { value: 'test@example.com' },
      });

      fireEvent.change(screen.getByLabelText('Password'), {
        target: { value: 'password12345' },
      });

      fireEvent.change(screen.getByLabelText('Confirm password'), {
        target: { value: 'password12345' },
      });

      fireEvent.click(
        screen.getByRole('button', { name: 'Create account' }),
      );

      await waitFor(() => {
        expect(registerMock).toHaveBeenCalledWith({
          full_name: 'Test User',
          email: 'test@example.com',
          password: 'password12345',
        });
      });

      expect(
        await screen.findByRole('heading', { name: 'Dashboard' }),
      ).toBeInTheDocument();
    });

    it('displays an error when registration fails', async () => {
      registerMock.mockRejectedValue(
        new Error('Email already registered.'),
      );

      renderAuthPage('/register');

      fireEvent.change(screen.getByLabelText('Full name'), {
        target: { value: 'Test User' },
      });

      fireEvent.change(screen.getByLabelText('Email address'), {
        target: { value: 'test@example.com' },
      });

      fireEvent.change(screen.getByLabelText('Password'), {
        target: { value: 'password12345' },
      });

      fireEvent.change(screen.getByLabelText('Confirm password'), {
        target: { value: 'password12345' },
      });

      fireEvent.click(
        screen.getByRole('button', { name: 'Create account' }),
      );

      expect(await screen.findByRole('alert')).toHaveTextContent(
        'Email already registered.',
      );
    });
  });

  describe('Authentication state', () => {
    it('restores an existing session on startup', async () => {
      refreshTokensMock.mockResolvedValue(mockAuthResponse);

      render(
        <AuthProvider>
          <AuthStateProbe />
        </AuthProvider>,
      );

      expect(await screen.findByTestId('auth-status')).toHaveTextContent(
        'Authenticated',
      );

      expect(screen.getByTestId('auth-user')).toHaveTextContent(
        'test@example.com',
      );

      expect(screen.getByTestId('auth-token')).toHaveTextContent(
        'test-access-token',
      );
    });

    it('updates authentication state on login and clears it on logout', async () => {
      loginMock.mockResolvedValue(mockAuthResponse);
      logoutMock.mockResolvedValue(undefined);

      render(
        <AuthProvider>
          <AuthStateProbe />
        </AuthProvider>,
      );

      expect(await screen.findByTestId('auth-status')).toHaveTextContent(
        'Not authenticated',
      );

      fireEvent.click(screen.getByRole('button', { name: 'Test login' }));

      await waitFor(() => {
        expect(screen.getByTestId('auth-status')).toHaveTextContent(
          'Authenticated',
        );
      });

      expect(screen.getByTestId('auth-user')).toHaveTextContent(
        'test@example.com',
      );

      fireEvent.click(screen.getByRole('button', { name: 'Test logout' }));

      await waitFor(() => {
        expect(screen.getByTestId('auth-status')).toHaveTextContent(
          'Not authenticated',
        );
      });

      expect(screen.getByTestId('auth-user')).toHaveTextContent('No user');
      expect(screen.getByTestId('auth-token')).toHaveTextContent('No token');
      expect(logoutMock).toHaveBeenCalledOnce();
    });
  });
});
