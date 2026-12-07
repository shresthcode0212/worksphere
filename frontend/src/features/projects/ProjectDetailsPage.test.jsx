import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router';

const {
  useAuthMock,
  getProjectMock,
  getProjectMembersMock,
  getMyOrganizationMembershipMock,
  getOrganizationMembersMock,
  assignProjectManagerMock,
  getProjectTasksMock,
  createTaskMock,
  updateTaskMock,
  deleteTaskMock,
} = vi.hoisted(() => ({
  useAuthMock: vi.fn(),
  getProjectMock: vi.fn(),
  getProjectMembersMock: vi.fn(),
  getMyOrganizationMembershipMock: vi.fn(),
  getOrganizationMembersMock: vi.fn(),
  assignProjectManagerMock: vi.fn(),
  getProjectTasksMock: vi.fn(),
  createTaskMock: vi.fn(),
  updateTaskMock: vi.fn(),
  deleteTaskMock: vi.fn(),
}));

vi.mock('../auth/useAuth', () => ({
  useAuth: useAuthMock,
}));

vi.mock('../../services/projects', () => ({
  getProject: getProjectMock,
  getProjectMembers: getProjectMembersMock,
  getMyOrganizationMembership: getMyOrganizationMembershipMock,
  getOrganizationMembers: getOrganizationMembersMock,
  assignProjectManager: assignProjectManagerMock,
}));

vi.mock('../../services/tasks', () => ({
  getProjectTasks: getProjectTasksMock,
  createTask: createTaskMock,
  updateTask: updateTaskMock,
  deleteTask: deleteTaskMock,
}));

const mockTask = {
  id: 'task-123',
  title: 'Build homepage',
  description: 'Create the homepage.',
  assigned_to: 'user-employee',
  status: 'todo',
  priority: 'medium',
};

import ProjectDetailsPage from './ProjectDetailsPage';

const mockProject = {
  id: 'project-123',
  name: 'Website Redesign',
  slug: 'website-redesign',
  description: 'Redesign the company website.',
  status: 'active',
};

const mockManager = {
  id: 'member-123',
  user_id: 'user-manager',
  full_name: 'Manager User',
  email: 'manager@example.com',
  role: 'manager',
};

const mockOrganizationMembers = [
  {
    user_id: 'user-manager',
    full_name: 'Manager User',
    email: 'manager@example.com',
    role: 'manager',
  },
  {
    user_id: 'user-employee',
    full_name: 'Employee User',
    email: 'employee@example.com',
    role: 'employee',
  },
];

function renderDetailsPage() {
  return render(
    <MemoryRouter initialEntries={['/projects/project-123']}>
      <Routes>
        <Route path="/projects/:projectId" element={<ProjectDetailsPage />} />
      </Routes>
    </MemoryRouter>
  );
}

describe('Project details page', () => {
  beforeEach(() => {
    vi.clearAllMocks();

    useAuthMock.mockReturnValue({
      user: {
        full_name: 'Test User',
        email: 'test@example.com',
      },
      accessToken: 'test-access-token',
      logout: vi.fn(),
    });

    getProjectMock.mockResolvedValue(mockProject);
    getProjectMembersMock.mockResolvedValue([]);
    getMyOrganizationMembershipMock.mockResolvedValue({
      organization_id: 'org-123',
      role: 'admin',
    });
    getOrganizationMembersMock.mockResolvedValue(mockOrganizationMembers);
    assignProjectManagerMock.mockResolvedValue({});
    getProjectTasksMock.mockResolvedValue([]);
    createTaskMock.mockResolvedValue({});
    updateTaskMock.mockResolvedValue({});
    deleteTaskMock.mockResolvedValue({});
  });

  it('loads and displays project details', async () => {
    renderDetailsPage();

    expect(await screen.findByRole('heading', { name: 'Website Redesign' })).toBeInTheDocument();

    expect(screen.getByText('website-redesign')).toBeInTheDocument();
    expect(screen.getByText('Redesign the company website.')).toBeInTheDocument();

    expect(getProjectMock).toHaveBeenCalledWith('project-123', 'test-access-token');

    expect(getProjectMembersMock).toHaveBeenCalledWith('project-123', 'test-access-token');
  });

  it('allows an admin to assign a project manager', async () => {
    getProjectMembersMock.mockResolvedValueOnce([]).mockResolvedValueOnce([mockManager]);

    renderDetailsPage();

    expect(await screen.findByRole('heading', { name: 'Website Redesign' })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Assign project manager'), {
      target: { value: 'user-manager' },
    });

    fireEvent.click(screen.getByRole('button', { name: 'Assign manager' }));

    expect(await screen.findByText('Project manager updated successfully.')).toBeInTheDocument();

    expect(assignProjectManagerMock).toHaveBeenCalledWith(
      'project-123',
      'user-manager',
      'test-access-token'
    );

    expect(screen.getByRole('combobox', { name: 'Assign project manager' })).toHaveValue(
      'user-manager'
    );
  });

  it('displays the current project manager', async () => {
    getProjectMembersMock.mockResolvedValue([mockManager]);

    renderDetailsPage();
    expect(
      await screen.findByText('manager@example.com', { selector: 'span' })
    ).toBeInTheDocument();

    expect(screen.getByText('Manager User', { selector: 'strong' })).toBeInTheDocument();

    expect(screen.getByRole('combobox', { name: 'Assign project manager' })).toHaveValue(
      'user-manager'
    );
  });

  it('allows employees to view details but not assign managers', async () => {
    getMyOrganizationMembershipMock.mockResolvedValue({
      organization_id: 'org-123',
      role: 'employee',
    });

    renderDetailsPage();

    expect(await screen.findByRole('heading', { name: 'Website Redesign' })).toBeInTheDocument();

    expect(screen.queryByLabelText('Assign project manager')).not.toBeInTheDocument();

    expect(getOrganizationMembersMock).not.toHaveBeenCalled();
    expect(assignProjectManagerMock).not.toHaveBeenCalled();
  });

  it('displays an error when project details cannot be loaded', async () => {
    getProjectMock.mockRejectedValue(new Error('Unable to load project details.'));

    renderDetailsPage();

    expect(await screen.findByRole('alert')).toHaveTextContent('Unable to load project details.');
  });
  it('allows an admin to create a task', async () => {
    getProjectMembersMock.mockResolvedValue([
      {
        user_id: 'user-employee',
        full_name: 'Employee User',
        email: 'employee@example.com',
        role: 'employee',
      },
    ]);
    renderDetailsPage();

    expect(await screen.findByRole('heading', { name: 'Website Redesign' })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Task title'), {
      target: { value: 'Build landing page' },
    });

    fireEvent.change(screen.getByLabelText('Description'), {
      target: { value: 'Create the new landing page.' },
    });

    fireEvent.change(screen.getByLabelText('Priority'), {
      target: { value: 'high' },
    });

    fireEvent.change(screen.getByLabelText('Assign to'), {
      target: { value: 'user-employee' },
    });

    fireEvent.click(screen.getByRole('button', { name: 'Create task' }));

    expect(await screen.findByText('Task created successfully.')).toBeInTheDocument();

    expect(createTaskMock).toHaveBeenCalledWith(
      'project-123',
      {
        title: 'Build landing page',
        description: 'Create the new landing page.',
        priority: 'high',
        assigned_to: 'user-employee',
      },
      'test-access-token'
    );
  });
});

it('allows an admin to edit a task', async () => {
  getProjectMembersMock.mockResolvedValue([
    {
      user_id: 'user-employee',
      full_name: 'Employee User',
      email: 'employee@example.com',
      role: 'employee',
    },
  ]);

  getProjectTasksMock.mockResolvedValue([mockTask]);

  renderDetailsPage();

  await screen.findByText('Build homepage');

  fireEvent.click(await screen.findByRole('button', { name: 'Edit' }));

  fireEvent.change(
    screen.getByLabelText('Task title', {
      selector: '#edit-task-title-task-123',
    }),
    {
      target: { value: 'Build dashboard' },
    }
  );

  fireEvent.change(
    screen.getByLabelText('Description', {
      selector: '#edit-task-description-task-123',
    }),
    {
      target: { value: 'Create the dashboard.' },
    }
  );

  fireEvent.change(
    screen.getByLabelText('Priority', {
      selector: '#edit-task-priority-task-123',
    }),
    {
      target: { value: 'high' },
    }
  );

  fireEvent.change(
    screen.getByLabelText('Assign to', {
      selector: '#edit-task-assignee-task-123',
    }),
    {
      target: { value: 'user-employee' },
    }
  );

  fireEvent.click(screen.getByRole('button', { name: 'Save changes' }));

  expect(await screen.findByText('Task updated successfully.')).toBeInTheDocument();

  expect(updateTaskMock).toHaveBeenCalledWith(
    'task-123',
    {
      title: 'Build dashboard',
      description: 'Create the dashboard.',
      priority: 'high',
      assigned_to: 'user-employee',
    },
    'test-access-token'
  );
});
