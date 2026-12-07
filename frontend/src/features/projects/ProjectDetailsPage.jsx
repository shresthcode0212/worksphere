import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useAuth } from '../auth/useAuth';
import {
  assignProjectManager,
  getMyOrganizationMembership,
  getOrganizationMembers,
  getProject,
  getProjectMembers,
} from '../../services/projects';
import { createTask, getProjectTasks, updateTask } from '../../services/tasks';
import '../dashboard/DashboardPage.css';
import './ProjectDetailsPage.css';

function ProjectDetailsPage() {
  const { projectId } = useParams();
  const { user, accessToken, logout } = useAuth();

  const [project, setProject] = useState(null);
  const [projectMembers, setProjectMembers] = useState([]);
  const [organizationMembers, setOrganizationMembers] = useState([]);
  const [role, setRole] = useState(null);
  const [selectedManager, setSelectedManager] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [tasks, setTasks] = useState([]);
  const [taskTitle, setTaskTitle] = useState('');
  const [taskDescription, setTaskDescription] = useState('');
  const [taskPriority, setTaskPriority] = useState('medium');
  const [taskAssignee, setTaskAssignee] = useState('');
  const [isCreatingTask, setIsCreatingTask] = useState(false);
  const [editingTaskId, setEditingTaskId] = useState(null);
  const [editTaskTitle, setEditTaskTitle] = useState('');
  const [editTaskDescription, setEditTaskDescription] = useState('');
  const [editTaskPriority, setEditTaskPriority] = useState('medium');
  const [editTaskAssignee, setEditTaskAssignee] = useState('');
  const [isSavingTask, setIsSavingTask] = useState(false);

  const canManageProject = ['admin', 'manager'].includes(role);
  const currentManager = projectMembers.find((member) => member.role === 'manager');
  const canManageTasks =
    ['admin', 'manager'].includes(role) || currentManager?.user_id === user?.id;

  const loadProjectDetails = useCallback(async () => {
    const [projectData, memberData, membership, taskData] = await Promise.all([
      getProject(projectId, accessToken),
      getProjectMembers(projectId, accessToken),
      getMyOrganizationMembership(accessToken),
      getProjectTasks(projectId, accessToken),
    ]);

    let organizationMemberData = [];

    if (['admin', 'manager'].includes(membership.role)) {
      organizationMemberData = await getOrganizationMembers(accessToken);
    }

    setProject(projectData);
    setProjectMembers(memberData);
    setRole(membership.role);
    setOrganizationMembers(organizationMemberData);
    setTasks(taskData);

    const manager = memberData.find((member) => member.role === 'manager');
    setSelectedManager(manager?.user_id || '');
  }, [projectId, accessToken]);

  useEffect(() => {
    let isMounted = true;

    async function load() {
      try {
        await loadProjectDetails();
      } catch (err) {
        if (isMounted) {
          setError(err.message || 'Unable to load project details.');
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    load();

    return () => {
      isMounted = false;
    };
  }, [loadProjectDetails]);

  async function handleAssignManager(event) {
    event.preventDefault();

    if (!selectedManager || selectedManager === currentManager?.user_id) {
      return;
    }

    setError('');
    setSuccess('');
    setIsSaving(true);

    try {
      await assignProjectManager(projectId, selectedManager, accessToken);
      await loadProjectDetails();
      setSuccess('Project manager updated successfully.');
    } catch (err) {
      setError(err.message || 'Unable to update project manager.');
    } finally {
      setIsSaving(false);
    }
  }

  async function handleCreateTask(event) {
    event.preventDefault();

    if (!taskTitle.trim()) {
      setError('Task title is required.');
      return;
    }

    setError('');
    setSuccess('');
    setIsCreatingTask(true);

    try {
      await createTask(
        projectId,
        {
          title: taskTitle.trim(),
          description: taskDescription.trim() || null,
          priority: taskPriority,
          assigned_to: taskAssignee || null,
        },
        accessToken
      );

      await loadProjectDetails();

      setTaskTitle('');
      setTaskDescription('');
      setTaskPriority('medium');
      setTaskAssignee('');
      setSuccess('Task created successfully.');
    } catch (err) {
      setError(err.message || 'Unable to create task.');
    } finally {
      setIsCreatingTask(false);
    }
  }

  function handleStartEditingTask(task) {
    setEditingTaskId(task.id);
    setEditTaskTitle(task.title);
    setEditTaskDescription(task.description || '');
    setEditTaskPriority(task.priority);
    setEditTaskAssignee(task.assigned_to || '');
    setError('');
    setSuccess('');
  }

  function handleCancelEditingTask() {
    setEditingTaskId(null);
    setEditTaskTitle('');
    setEditTaskDescription('');
    setEditTaskPriority('medium');
    setEditTaskAssignee('');
  }

  async function handleUpdateTask(event, taskId) {
    event.preventDefault();

    if (!editTaskTitle.trim()) {
      setError('Task title is required.');
      return;
    }

    setError('');
    setSuccess('');
    setIsSavingTask(true);

    try {
      await updateTask(
        taskId,
        {
          title: editTaskTitle.trim(),
          description: editTaskDescription.trim() || null,
          priority: editTaskPriority,
          assigned_to: editTaskAssignee || null,
        },
        accessToken
      );

      await loadProjectDetails();
      handleCancelEditingTask();
      setSuccess('Task updated successfully.');
    } catch (err) {
      setError(err.message || 'Unable to update task.');
    } finally {
      setIsSavingTask(false);
    }
  }

  if (isLoading) {
    return (
      <main className="dashboard-loading">
        <div className="dashboard-spinner" />
        <p>Loading project details...</p>
      </main>
    );
  }

  if (!project) {
    return (
      <main className="dashboard-loading">
        <p role="alert">{error || 'Project not found.'}</p>
        <Link to="/projects">Back to projects</Link>
      </main>
    );
  }

  return (
    <div className="dashboard-layout">
      <aside className="dashboard-sidebar">
        <Link className="dashboard-brand" to="/dashboard">
          Work<span>Sphere</span>
        </Link>

        <p className="sidebar-label">WORKSPACE</p>

        <nav className="dashboard-nav" aria-label="Main navigation">
          <Link className="nav-link" to="/dashboard">
            <span>▦</span> Overview
          </Link>
          <Link className="nav-link active" to="/projects">
            <span>▤</span> Projects
          </Link>
          <Link className="nav-link" to="/tasks">
            <span>✓</span> Tasks
          </Link>
          <Link className="nav-link" to="/settings">
            <span>⚙</span> Settings
          </Link>
        </nav>

        <div className="sidebar-user">
          <div className="user-avatar">{user?.full_name?.charAt(0)?.toUpperCase() || 'U'}</div>
          <div className="user-details">
            <strong>{user?.full_name}</strong>
            <span>{role || 'Workspace Member'}</span>
          </div>
          <button className="logout-button" onClick={logout} aria-label="Log out" title="Log out">
            ↗
          </button>
        </div>
      </aside>

      <main className="dashboard-main project-details-main">
        <Link className="project-back-link" to="/projects">
          ← Back to projects
        </Link>

        <header className="project-details-header">
          <div>
            <p className="dashboard-eyebrow">PROJECT</p>
            <h1>{project.name}</h1>
            <p className="dashboard-subtitle">{project.slug}</p>
          </div>

          <span className={`projects-status ${project.status}`}>
            {project.status.replaceAll('_', ' ')}
          </span>
        </header>

        {error && (
          <div className="projects-error" role="alert">
            {error}
          </div>
        )}

        {success && (
          <div className="project-success" role="status">
            {success}
          </div>
        )}

        <section className="project-details-panel">
          <h2>About this project</h2>
          <p>{project.description || 'No description provided.'}</p>
        </section>

        <section className="project-details-panel">
          <h2>Project manager</h2>

          {currentManager ? (
            <div className="project-manager-current">
              <div className="project-member-avatar">
                {currentManager.full_name.charAt(0).toUpperCase()}
              </div>
              <div>
                <strong>{currentManager.full_name}</strong>
                <span>{currentManager.email}</span>
              </div>
            </div>
          ) : (
            <p className="project-no-manager">No manager assigned yet.</p>
          )}

          {canManageProject && (
            <form className="project-manager-form" onSubmit={handleAssignManager}>
              <div className="projects-field">
                <label htmlFor="project-manager">Assign project manager</label>
                <select
                  id="project-manager"
                  value={selectedManager}
                  onChange={(event) => setSelectedManager(event.target.value)}
                >
                  <option value="">Select a manager</option>
                  {organizationMembers.map((member) => (
                    <option key={member.user_id} value={member.user_id}>
                      {member.full_name} ({member.email}) — {member.role}
                    </option>
                  ))}
                </select>
              </div>

              <button
                className="projects-primary-button"
                type="submit"
                disabled={
                  isSaving || !selectedManager || selectedManager === currentManager?.user_id
                }
              >
                {isSaving ? 'Saving...' : 'Assign manager'}
              </button>
            </form>
          )}
        </section>

        <section className="project-details-panel">
          {canManageTasks && project.status === 'active' && (
            <form className="task-create-form" onSubmit={handleCreateTask}>
              <h2>Create a task</h2>

              <div className="projects-field">
                <label htmlFor="task-title">Task title</label>
                <input
                  id="task-title"
                  type="text"
                  value={taskTitle}
                  onChange={(event) => setTaskTitle(event.target.value)}
                  placeholder="Enter task title"
                  minLength={2}
                  maxLength={200}
                  required
                />
              </div>

              <div className="projects-field">
                <label htmlFor="task-description">Description</label>
                <textarea
                  id="task-description"
                  value={taskDescription}
                  onChange={(event) => setTaskDescription(event.target.value)}
                  placeholder="Describe the task"
                  rows={3}
                />
              </div>

              <div className="projects-field">
                <label htmlFor="task-priority">Priority</label>
                <select
                  id="task-priority"
                  value={taskPriority}
                  onChange={(event) => setTaskPriority(event.target.value)}
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>

              <div className="projects-field">
                <label htmlFor="task-assignee">Assign to</label>
                <select
                  id="task-assignee"
                  value={taskAssignee}
                  onChange={(event) => setTaskAssignee(event.target.value)}
                >
                  <option value="">Unassigned</option>
                  {projectMembers.map((member) => (
                    <option key={member.user_id} value={member.user_id}>
                      {member.full_name} ({member.email})
                    </option>
                  ))}
                </select>
              </div>

              <button
                className="projects-primary-button"
                type="submit"
                disabled={isCreatingTask || !taskTitle.trim()}
              >
                {isCreatingTask ? 'Creating task...' : 'Create task'}
              </button>
            </form>
          )}
          <div className="project-members-heading">
            <h2>Project tasks</h2>
            <span>{tasks.length} tasks</span>
          </div>

          <div className="task-summary">
            {[
              ['To do', 'todo'],
              ['In progress', 'in_progress'],
              ['In review', 'in_review'],
              ['Completed', 'completed'],
            ].map(([label, status]) => (
              <div className="task-summary-item" key={status}>
                <strong>{tasks.filter((task) => task.status === status).length}</strong>
                <span>{label}</span>
              </div>
            ))}
          </div>

          {tasks.length === 0 ? (
            <p className="project-no-manager">No tasks have been created for this project.</p>
          ) : (
            <div className="project-tasks-list">
              {tasks.map((task) => (
                <article className="project-task-row" key={task.id}>
                  {editingTaskId === task.id ? (
                    <form
                      className="task-edit-form"
                      onSubmit={(event) => handleUpdateTask(event, task.id)}
                    >
                      <div className="projects-field">
                        <label htmlFor={`edit-task-title-${task.id}`}>Task title</label>
                        <input
                          id={`edit-task-title-${task.id}`}
                          value={editTaskTitle}
                          onChange={(event) => setEditTaskTitle(event.target.value)}
                          minLength={2}
                          maxLength={200}
                          required
                        />
                      </div>

                      <div className="projects-field">
                        <label htmlFor={`edit-task-description-${task.id}`}>Description</label>
                        <textarea
                          id={`edit-task-description-${task.id}`}
                          value={editTaskDescription}
                          onChange={(event) => setEditTaskDescription(event.target.value)}
                          rows={3}
                        />
                      </div>

                      <div className="projects-field">
                        <label htmlFor={`edit-task-priority-${task.id}`}>Priority</label>
                        <select
                          id={`edit-task-priority-${task.id}`}
                          value={editTaskPriority}
                          onChange={(event) => setEditTaskPriority(event.target.value)}
                        >
                          <option value="low">Low</option>
                          <option value="medium">Medium</option>
                          <option value="high">High</option>
                          <option value="urgent">Urgent</option>
                        </select>
                      </div>

                      <div className="projects-field">
                        <label htmlFor={`edit-task-assignee-${task.id}`}>Assign to</label>
                        <select
                          id={`edit-task-assignee-${task.id}`}
                          value={editTaskAssignee}
                          onChange={(event) => setEditTaskAssignee(event.target.value)}
                        >
                          <option value="">Unassigned</option>
                          {projectMembers.map((member) => (
                            <option key={member.user_id} value={member.user_id}>
                              {member.full_name} ({member.email})
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="task-actions">
                        <button type="submit" disabled={isSavingTask}>
                          {isSavingTask ? 'Saving...' : 'Save changes'}
                        </button>
                        <button
                          type="button"
                          onClick={handleCancelEditingTask}
                          disabled={isSavingTask}
                        >
                          Cancel
                        </button>
                      </div>
                    </form>
                  ) : (
                    <>
                      <div className="project-task-info">
                        <strong>{task.title}</strong>
                        <span>{task.description || 'No description provided.'}</span>
                      </div>

                      <span className={`task-status ${task.status}`}>
                        {task.status.replaceAll('_', ' ')}
                      </span>

                      <span className={`task-priority ${task.priority}`}>{task.priority}</span>

                      {canManageTasks && project.status === 'active' && (
                        <button type="button" onClick={() => handleStartEditingTask(task)}>
                          Edit
                        </button>
                      )}
                    </>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default ProjectDetailsPage;
