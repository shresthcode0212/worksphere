import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import AppRouter from '../../app/AppRouter';
import { AuthProvider } from '../auth/AuthContext';
import { ThemeProvider } from '../theme/ThemeContext';

const { refreshTokensMock, getProjectsMock, getMyOrganizationMembershipMock, createProjectMock } =
  vi.hoisted(() => ({
    refreshTokensMock: vi.fn(),
    getProjectsMock: vi.fn(),
    getMyOrganizationMembershipMock: vi.fn(),
    createProjectMock: vi.fn(),
  }));

vi.mock('../../services/auth', () => ({
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  refreshTokens: refreshTokensMock,
}));

vi.mock('../../services/projects', () => ({
  getProjects: getProjectsMock,
  getMyOrganizationMembership: getMyOrganizationMembershipMock,
  createProject: createProjectMock,
}));

const mockProjects = [
  {
    id: 'project-1',
    name: 'Website Redesign',
    slug: 'website-redesign',
    description: 'Redesign the company website.',
    status: 'active',
    created_at: '2026-12-01T00:00:00Z',
  },
  {
    id: 'project-2',
    name: 'Mobile Application',
    slug: 'mobile-application',
    description: 'Build a mobile application.',
    status: 'archived',
    created_at: '2026-12-01T00:00:00Z',
  },
];

function createAuthResponse() {
  return {
    access_token: 'test-access-token',
    token_type: 'bearer',
    user: {
      id: 'user-123',
      full_name: 'Test User',
      email: 'test@example.com',
      is_active: true,
      is_platform_admin: false,
    },
  };
}

function renderApp() {
  window.history.pushState({}, '', '/projects');

  return render(
    <ThemeProvider>
      <AuthProvider>
        <AppRouter />
      </AuthProvider>
    </ThemeProvider>
  );
}

describe('Projects page', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    refreshTokensMock.mockResolvedValue(createAuthResponse());
    getProjectsMock.mockResolvedValue(mockProjects);
    getMyOrganizationMembershipMock.mockResolvedValue({
      organization_id: 'org-123',
      role: 'admin',
    });
  });

  it('displays projects loaded from the API', async () => {
    renderApp();

    expect(await screen.findByRole('heading', { name: 'Projects' })).toBeInTheDocument();

    expect(screen.getByText('Website Redesign')).toBeInTheDocument();
    expect(screen.getByText('Mobile Application')).toBeInTheDocument();

    expect(getProjectsMock).toHaveBeenCalledWith('test-access-token');
  });

  it('filters projects using the search field', async () => {
    renderApp();

    await screen.findByText('Website Redesign');

    fireEvent.change(screen.getByRole('searchbox'), {
      target: { value: 'Mobile' },
    });

    expect(screen.getByText('Mobile Application')).toBeInTheDocument();
    expect(screen.queryByText('Website Redesign')).not.toBeInTheDocument();
  });

  it('filters projects by status', async () => {
    renderApp();

    await screen.findByText('Website Redesign');

    fireEvent.click(screen.getByRole('button', { name: 'Archived' }));

    expect(screen.getByText('Mobile Application')).toBeInTheDocument();
    expect(screen.queryByText('Website Redesign')).not.toBeInTheDocument();
  });

  it('creates a project with an automatically generated slug', async () => {
    createProjectMock.mockResolvedValue({
      id: 'project-3',
      name: 'New Dashboard',
      slug: 'new-dashboard',
      description: 'Build a new dashboard.',
      status: 'active',
      created_at: '2026-12-02T00:00:00Z',
    });

    renderApp();

    await screen.findByText('Website Redesign');

    fireEvent.click(screen.getByRole('button', { name: '+ New project' }));

    fireEvent.change(screen.getByLabelText('Project name'), {
      target: { value: 'New Dashboard' },
    });

    expect(screen.getByLabelText('Project slug')).toHaveValue('new-dashboard');

    fireEvent.change(screen.getByLabelText('Description (optional)'), {
      target: { value: 'Build a new dashboard.' },
    });

    fireEvent.click(screen.getByRole('button', { name: 'Create project' }));

    expect(await screen.findByText('New Dashboard')).toBeInTheDocument();

    expect(createProjectMock).toHaveBeenCalledWith(
      {
        name: 'New Dashboard',
        slug: 'new-dashboard',
        description: 'Build a new dashboard.',
      },
      'test-access-token'
    );
  });

  it('does not allow employees to create projects', async () => {
    getMyOrganizationMembershipMock.mockResolvedValue({
      organization_id: 'org-123',
      role: 'employee',
    });

    renderApp();

    await screen.findByText('Website Redesign');

    expect(screen.queryByRole('button', { name: '+ New project' })).not.toBeInTheDocument();
  });

  it('displays an error when projects cannot be loaded', async () => {
    getProjectsMock.mockRejectedValue(new Error('Unable to load projects.'));

    renderApp();

    expect(await screen.findByRole('alert')).toHaveTextContent('Unable to load projects.');
  });
});
