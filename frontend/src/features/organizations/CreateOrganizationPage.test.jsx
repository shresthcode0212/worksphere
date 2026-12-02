
import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import AppRouter from '../../app/AppRouter';
import { AuthProvider } from '../auth/AuthContext';

const {
  refreshTokensMock,
  createOrganizationMock,
} = vi.hoisted(() => ({
  refreshTokensMock: vi.fn(),
  createOrganizationMock: vi.fn(),
}));

vi.mock('../../services/auth', () => ({
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  refreshTokens: refreshTokensMock,
}));

vi.mock('../../services/organizations', () => ({
  createOrganization: createOrganizationMock,
}));

const mockOrganization = {
  id: 'org-123',
  name: 'Acme Technologies',
  slug: 'acme-technologies',
  is_active: true,
  created_at: '2026-12-01T00:00:00Z',
};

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

function renderApp(initialPath = '/organizations/new') {
  window.history.pushState({}, '', initialPath);

  return render(
    <AuthProvider>
      <AppRouter />
    </AuthProvider>,
  );
}

describe('Organization creation page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('allows platform administrators to access the page', async () => {
    refreshTokensMock.mockResolvedValue(
      createAuthResponse(true),
    );

    renderApp();

    expect(
      await screen.findByRole('heading', {
        name: 'Create organization',
      }),
    ).toBeInTheDocument();

    expect(
      screen.getByLabelText('Organization name'),
    ).toBeInTheDocument();

    expect(
      screen.getByLabelText('Organization slug'),
    ).toBeInTheDocument();

    expect(
      screen.getByLabelText('Initial administrator email'),
    ).toBeInTheDocument();
  });

  it('redirects regular users to the dashboard', async () => {
    refreshTokensMock.mockResolvedValue(
      createAuthResponse(false),
    );

    renderApp();

    expect(
      await screen.findByRole('heading', {
        name: 'Dashboard',
      }),
    ).toBeInTheDocument();

    expect(
      screen.queryByRole('heading', {
        name: 'Create organization',
      }),
    ).not.toBeInTheDocument();
  });

  it('creates an organization with the submitted data', async () => {
    refreshTokensMock.mockResolvedValue(
      createAuthResponse(true),
    );

    createOrganizationMock.mockResolvedValue(
      mockOrganization,
    );

    renderApp();

    await screen.findByRole('heading', {
      name: 'Create organization',
    });

    fireEvent.change(
      screen.getByLabelText('Organization name'),
      {
        target: { value: 'Acme Technologies' },
      },
    );

    fireEvent.change(
      screen.getByLabelText('Organization slug'),
      {
        target: { value: 'acme-technologies' },
      },
    );

    fireEvent.change(
      screen.getByLabelText('Initial administrator email'),
      {
        target: { value: 'admin@example.com' },
      },
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create organization',
      }),
    );

    expect(
      await screen.findByRole('status'),
    ).toHaveTextContent('Organization created successfully.');

    expect(createOrganizationMock).toHaveBeenCalledWith(
      {
        name: 'Acme Technologies',
        slug: 'acme-technologies',
        admin_email: 'admin@example.com',
      },
      'test-access-token',
    );
  });

  it('displays the created organization details', async () => {
    refreshTokensMock.mockResolvedValue(
      createAuthResponse(true),
    );

    createOrganizationMock.mockResolvedValue(
      mockOrganization,
    );

    renderApp();

    await screen.findByRole('heading', {
      name: 'Create organization',
    });

    fireEvent.change(
      screen.getByLabelText('Organization name'),
      {
        target: { value: 'Acme Technologies' },
      },
    );

    fireEvent.change(
      screen.getByLabelText('Organization slug'),
      {
        target: { value: 'acme-technologies' },
      },
    );

    fireEvent.change(
      screen.getByLabelText('Initial administrator email'),
      {
        target: { value: 'admin@example.com' },
      },
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create organization',
      }),
    );

    expect(
      await screen.findByText('Name: Acme Technologies'),
    ).toBeInTheDocument();

    expect(
      screen.getByText('Slug: acme-technologies'),
    ).toBeInTheDocument();
  });

  it('displays an error when organization creation fails', async () => {
    refreshTokensMock.mockResolvedValue(
      createAuthResponse(true),
    );

    createOrganizationMock.mockRejectedValue(
      new Error('An organization with this slug already exists.'),
    );

    renderApp();

    await screen.findByRole('heading', {
      name: 'Create organization',
    });

    fireEvent.change(
      screen.getByLabelText('Organization name'),
      {
        target: { value: 'Acme Technologies' },
      },
    );

    fireEvent.change(
      screen.getByLabelText('Organization slug'),
      {
        target: { value: 'acme-technologies' },
      },
    );

    fireEvent.change(
      screen.getByLabelText('Initial administrator email'),
      {
        target: { value: 'admin@example.com' },
      },
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create organization',
      }),
    );

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'An organization with this slug already exists.',
    );
  });
});
