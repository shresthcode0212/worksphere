import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import { getProjects } from '../../services/projects';
import { getProjectTasks } from '../../services/tasks';
import { updateTask } from '../../services/tasks';
import '../dashboard/DashboardPage.css';
import './TasksPage.css';

const STATUSES = ['todo', 'in_progress', 'in_review', 'completed'];
const PRIORITIES = ['low', 'medium', 'high', 'urgent'];

function formatLabel(value) {
  return value.replaceAll('_', ' ');
}

function TasksPage() {
  const { user, accessToken, logout } = useAuth();

  const [tasks, setTasks] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [updatingTaskId, setUpdatingTaskId] = useState(null);

  useEffect(() => {
    let isMounted = true;

    async function loadTasks() {
      setIsLoading(true);
      setError('');

      try {
        const projects = await getProjects(accessToken);

        const projectTasks = await Promise.all(
          projects.map(async (project) => {
            const projectTaskList = await getProjectTasks(project.id, accessToken);

            return projectTaskList.map((task) => ({
              ...task,
              project_name: project.name,
            }));
          })
        );

        if (isMounted) {
          setTasks(projectTasks.flat());
        }
      } catch (err) {
        if (isMounted) setError(err.message);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    loadTasks();

    return () => {
      isMounted = false;
    };
  }, [accessToken]);

  const filteredTasks = useMemo(() => {
    const query = search.trim().toLowerCase();

    return tasks.filter((task) => {
      const matchesSearch =
        task.title.toLowerCase().includes(query) || task.project_name.toLowerCase().includes(query);

      const matchesStatus = statusFilter === 'all' || task.status === statusFilter;
      const matchesPriority = priorityFilter === 'all' || task.priority === priorityFilter;

      return matchesSearch && matchesStatus && matchesPriority;
    });
  }, [tasks, search, statusFilter, priorityFilter]);

  async function handleStatusChange(task, status) {
    setError('');
    setUpdatingTaskId(task.id);

    try {
      const updatedTask = await updateTask(task.id, { status }, accessToken);

      setTasks((current) =>
        current.map((item) => (item.id === task.id ? { ...item, ...updatedTask } : item))
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdatingTaskId(null);
    }
  }

  if (isLoading) {
    return (
      <main className="dashboard-loading">
        <div className="dashboard-spinner" />
        <p>Loading your tasks...</p>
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
          <Link className="nav-link" to="/organization/members">
            <span>♙</span> Members
          </Link>
          <Link className="nav-link" to="/projects">
            <span>▤</span> Projects
          </Link>
          <Link className="nav-link active" to="/tasks">
            <span>✓</span> Tasks
          </Link>
          <Link className="nav-link" to="/settings">
            <span>⚙</span> Settings
          </Link>

          {user?.is_platform_admin && (
            <>
              <p className="sidebar-label sidebar-label-spaced">ADMINISTRATION</p>
              <Link className="nav-link" to="/organizations">
                <span>▦</span> All organizations
              </Link>
              <Link className="nav-link" to="/organizations/new">
                <span>＋</span> Create organization
              </Link>
            </>
          )}
        </nav>

        <div className="sidebar-user">
          <div className="user-avatar">{user?.full_name?.charAt(0)?.toUpperCase() || 'U'}</div>
          <div className="user-details">
            <strong>{user?.full_name}</strong>
            <span>{user?.is_platform_admin ? 'Platform Admin' : 'Workspace Member'}</span>
          </div>
          <button className="logout-button" onClick={logout} aria-label="Log out" title="Log out">
            ↗
          </button>
        </div>
      </aside>

      <main className="dashboard-main tasks-main">
        <header className="tasks-header">
          <div>
            <p className="dashboard-eyebrow">WORKSPACE</p>
            <h1>Tasks</h1>
            <p className="dashboard-subtitle">Track and manage tasks across your projects.</p>
          </div>
          <div className="tasks-total">
            <strong>{tasks.length}</strong>
            <span>Total tasks</span>
          </div>
        </header>

        {error && (
          <div className="dashboard-message error-message" role="alert">
            {error}
          </div>
        )}

        <section className="tasks-summary" aria-label="Task summary">
          {STATUSES.map((status) => (
            <article className="tasks-summary-card" key={status}>
              <span>{formatLabel(status)}</span>
              <strong>{tasks.filter((task) => task.status === status).length}</strong>
            </article>
          ))}
        </section>

        <section className="tasks-toolbar" aria-label="Task filters">
          <input
            type="search"
            aria-label="Search tasks"
            placeholder="Search tasks or projects..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
          >
            <option value="all">All statuses</option>
            {STATUSES.map((status) => (
              <option value={status} key={status}>
                {formatLabel(status)}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by priority"
            value={priorityFilter}
            onChange={(event) => setPriorityFilter(event.target.value)}
          >
            <option value="all">All priorities</option>
            {PRIORITIES.map((priority) => (
              <option value={priority} key={priority}>
                {priority}
              </option>
            ))}
          </select>
        </section>

        <div className="tasks-results-heading">
          <h2>All tasks</h2>
          <span>{filteredTasks.length} tasks</span>
        </div>

        {filteredTasks.length === 0 ? (
          <section className="tasks-empty">
            <div className="tasks-empty-icon">✓</div>
            <h2>{tasks.length === 0 ? 'No tasks yet' : 'No matching tasks'}</h2>
            <p>
              {tasks.length === 0
                ? 'Tasks created in your accessible projects will appear here.'
                : 'Try changing your search or filters.'}
            </p>
          </section>
        ) : (
          <section className="tasks-list" aria-label="All tasks">
            {filteredTasks.map((task) => (
              <article className="tasks-card" key={task.id}>
                <div className={`task-priority ${task.priority}`} />

                <div className="tasks-card-info">
                  <h3>{task.title}</h3>
                  <Link to={`/projects/${task.project_id}`}>{task.project_name}</Link>
                  {task.description && <p>{task.description}</p>}
                </div>

                <span className={`task-status ${task.status}`}>{formatLabel(task.status)}</span>

                <span className={`tasks-priority-label ${task.priority}`}>{task.priority}</span>

                <select
                  aria-label={`Status for ${task.title}`}
                  value={task.status}
                  disabled={updatingTaskId === task.id}
                  onChange={(event) => handleStatusChange(task, event.target.value)}
                >
                  {STATUSES.map((status) => (
                    <option value={status} key={status}>
                      {formatLabel(status)}
                    </option>
                  ))}
                </select>
              </article>
            ))}
          </section>
        )}
      </main>
    </div>
  );
}

export default TasksPage;
