import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import { getDashboardData } from '../../services/dashboard';
import './DashboardPage.css';

function DashboardPage() {
  const { user, accessToken, logout } = useAuth();

  const [data, setData] = useState({
    projects: [],
    tasks: [],
    activity: [],
  });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [hasNoOrganization, setHasNoOrganization] = useState(false);

  useEffect(() => {
    let isMounted = true;

    async function loadDashboard() {
      setIsLoading(true);
      setError('');
      setHasNoOrganization(false);

      try {
        const result = await getDashboardData(accessToken);
        if (isMounted) setData(result);
      } catch (err) {
        if (isMounted) {
          if (err.status === 403) {
            setHasNoOrganization(true);
          } else {
            setError(err.message);
          }
        }
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    loadDashboard();

    return () => {
      isMounted = false;
    };
  }, [accessToken]);

  const tasks = data.tasks;
  const inProgress = tasks.filter((task) => task.status === 'in_progress').length;
  const completed = tasks.filter((task) => task.status === 'completed').length;
  const myTasks = tasks.filter((task) => task.assigned_to === user?.id);

  const completionRate = tasks.length ? Math.round((completed / tasks.length) * 100) : 0;

  const recentProjects = [...data.projects].slice(0, 5);

  const recentTasks = [...myTasks]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 6);

  const recentActivity = data.activity || [];

  if (isLoading) {
    return (
      <main className="dashboard-loading">
        <div className="dashboard-spinner" />
        <p>Loading your workspace...</p>
      </main>
    );
  }

  return (
    <div className="dashboard-layout">
      <aside className="dashboard-sidebar">
        <Link className="dashboard-brand" to="/dashboard">
          Work<span>Sphere</span>
        </Link>

        <nav className="dashboard-nav" aria-label="Main navigation">
          <Link className="nav-link active" to="/dashboard">
            <span>▦</span> Overview
          </Link>

          {!hasNoOrganization && (
            <>
              <Link className="nav-link" to="/organization/members">
                <span>♙</span> Members
              </Link>

              <Link className="nav-link" to="/projects">
                <span>▤</span> Projects
              </Link>

              <Link className="nav-link" to="/tasks">
                <span>✓</span> Tasks
              </Link>
            </>
          )}

          <Link className="nav-link" to="/settings">
            <span>⚙</span> Settings
          </Link>

          {user?.is_platform_admin && (
            <>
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

      <main className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <p className="dashboard-eyebrow">YOUR WORKSPACE</p>

            <h1>Good day, {user?.full_name?.split(' ')[0] || 'there'}.</h1>

            <p className="dashboard-subtitle">Here's what's happening with your work today.</p>
          </div>

          <div className="header-date">
            {new Intl.DateTimeFormat('en-IN', {
              weekday: 'long',
              day: 'numeric',
              month: 'long',
              year: 'numeric',
            }).format(new Date())}
          </div>
        </header>

        {error && (
          <div className="dashboard-message error-message" role="alert">
            {error}
          </div>
        )}

        {hasNoOrganization ? (
          <section className="dashboard-empty">
            <div className="empty-icon">⌂</div>

            <h2>No organization workspace yet</h2>

            <p>
              Your account is not currently a member of an active organization. Ask a platform
              administrator to create an organization or assign you as its administrator.
            </p>

            {user?.is_platform_admin && (
              <Link className="dashboard-primary-button" to="/organizations/new">
                Create an organization
              </Link>
            )}
          </section>
        ) : (
          <>
            <section className="dashboard-stats" aria-label="Workspace statistics">
              <article className="stat-card">
                <span className="stat-icon purple">▤</span>
                <p>Total projects</p>
                <strong>{data.projects.length}</strong>
                <span className="stat-caption">Projects you can access</span>
              </article>

              <article className="stat-card">
                <span className="stat-icon blue">✓</span>
                <p>Total tasks</p>
                <strong>{tasks.length}</strong>
                <span className="stat-caption">Across your projects</span>
              </article>

              <article className="stat-card">
                <span className="stat-icon orange">◷</span>
                <p>In progress</p>
                <strong>{inProgress}</strong>
                <span className="stat-caption">Tasks being worked on</span>
              </article>

              <article className="stat-card stat-card-highlight">
                <span className="stat-icon green">✓</span>
                <p>Completed</p>
                <strong>{completed}</strong>
                <span className="stat-caption">Finished tasks</span>
              </article>
            </section>

            <section className="dashboard-overview-grid">
              <article className="dashboard-panel productivity-card">
                <div className="panel-heading">
                  <div>
                    <h2>Task productivity</h2>
                    <p>Overall workspace completion</p>
                  </div>

                  <span className="productivity-label">OVERVIEW</span>
                </div>

                <div className="productivity-content">
                  <div className="completion-ring" style={{ '--progress': `${completionRate}%` }}>
                    <div className="completion-ring-inner">
                      <strong>{completionRate}%</strong>
                      <span>Completed</span>
                    </div>
                  </div>

                  <div className="productivity-details">
                    <div className="productivity-stat">
                      <span className="legend-dot completed-dot" />
                      <span>Completed tasks</span>
                      <strong>{completed}</strong>
                    </div>

                    <div className="productivity-stat">
                      <span className="legend-dot progress-dot" />
                      <span>In progress</span>
                      <strong>{inProgress}</strong>
                    </div>

                    <div className="productivity-stat">
                      <span className="legend-dot pending-dot" />
                      <span>Other tasks</span>
                      <strong>{tasks.length - completed - inProgress}</strong>
                    </div>
                  </div>
                </div>

                <div
                  className="progress-track"
                  aria-label={`${completionRate}% of tasks completed`}
                >
                  <div style={{ width: `${completionRate}%` }} />
                </div>

                <p className="productivity-footnote">
                  {completed} of {tasks.length} workspace tasks completed
                </p>
              </article>

              <article className="dashboard-panel quick-access-card">
                <div className="panel-heading">
                  <div>
                    <h2>Quick access</h2>
                    <p>Jump back into your work</p>
                  </div>
                </div>

                <Link className="quick-access-link" to="/projects">
                  <span className="quick-access-icon purple">▤</span>

                  <span>
                    <strong>Projects</strong>
                    <small>Explore your projects</small>
                  </span>

                  <span className="quick-access-arrow">↗</span>
                </Link>

                <Link className="quick-access-link" to="/tasks">
                  <span className="quick-access-icon green">✓</span>

                  <span>
                    <strong>My tasks</strong>
                    <small>Review assigned tasks</small>
                  </span>

                  <span className="quick-access-arrow">↗</span>
                </Link>

                <Link className="quick-access-link" to="/organization/members">
                  <span className="quick-access-icon orange">♙</span>

                  <span>
                    <strong>Team members</strong>
                    <small>View your workspace team</small>
                  </span>

                  <span className="quick-access-arrow">↗</span>
                </Link>
              </article>
            </section>

            <section className="dashboard-content-grid">
              <article className="dashboard-panel projects-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Recent projects</h2>
                    <p>Your latest accessible projects</p>
                  </div>

                  <Link to="/projects">View all ↗</Link>
                </div>

                {recentProjects.length === 0 ? (
                  <div className="panel-empty">No projects available yet.</div>
                ) : (
                  <div className="project-list">
                    {recentProjects.map((project) => (
                      <article className="project-row" key={project.id}>
                        <div className="project-mark">{project.name.charAt(0).toUpperCase()}</div>

                        <div className="project-info">
                          <strong>{project.name}</strong>
                          <span>{project.slug}</span>
                        </div>

                        <span className={`project-status ${project.status}`}>{project.status}</span>
                      </article>
                    ))}
                  </div>
                )}
              </article>

              <article className="dashboard-panel tasks-panel">
                <div className="panel-heading">
                  <div>
                    <h2>My tasks</h2>
                    <p>Your recently assigned work</p>
                  </div>

                  <Link to="/tasks">View all ↗</Link>
                </div>

                {recentTasks.length === 0 ? (
                  <div className="panel-empty">No tasks assigned to you yet.</div>
                ) : (
                  <div className="task-list">
                    {recentTasks.map((task) => (
                      <article className="task-row" key={task.id}>
                        <div className={`task-priority ${task.priority}`} />

                        <div className="task-info">
                          <strong>{task.title}</strong>
                          <span>{task.project_name}</span>
                        </div>

                        <span className={`task-status ${task.status}`}>
                          {task.status.replaceAll('_', ' ')}
                        </span>
                      </article>
                    ))}
                  </div>
                )}
              </article>
            </section>

            <section className="dashboard-activity-section">
              <article className="dashboard-panel activity-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Recent activity</h2>
                    <p>Latest updates across your workspace</p>
                  </div>

                  <span className="productivity-label">LIVE HISTORY</span>
                </div>

                {recentActivity.length === 0 ? (
                  <div className="panel-empty">No activity recorded yet.</div>
                ) : (
                  <div className="activity-list">
                    {recentActivity.map((item) => {
                      const resourceName =
                        item.details?.task_title ||
                        item.details?.project_name ||
                        item.resource_type;

                      return (
                        <article className="activity-row" key={item.id}>
                          <div className="activity-marker">•</div>

                          <div className="activity-info">
                            <strong>
                              {item.actor_name}{' '}
                              {item.action.replaceAll('.', ' ').replaceAll('_', ' ')}
                            </strong>

                            <span>{resourceName}</span>
                          </div>

                          <time dateTime={item.created_at}>
                            {new Intl.DateTimeFormat('en-IN', {
                              day: 'numeric',
                              month: 'short',
                              hour: '2-digit',
                              minute: '2-digit',
                            }).format(new Date(item.created_at))}
                          </time>
                        </article>
                      );
                    })}
                  </div>
                )}
              </article>
            </section>
          </>
        )}
      </main>
    </div>
  );
}

export default DashboardPage;
