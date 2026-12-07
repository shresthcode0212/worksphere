import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import { createProject, getMyOrganizationMembership, getProjects } from '../../services/projects';
import '../dashboard/DashboardPage.css';
import './ProjectsPage.css';

function makeSlug(value) {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
}

function ProjectsPage() {
  const { user, accessToken, logout } = useAuth();

  const [projects, setProjects] = useState([]);
  const [role, setRole] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [description, setDescription] = useState('');
  const [slugTouched, setSlugTouched] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const canCreateProject = ['admin', 'manager'].includes(role);

  useEffect(() => {
    let isMounted = true;

    async function loadProjects() {
      setIsLoading(true);
      setError('');

      try {
        const [projectData, membership] = await Promise.all([
          getProjects(accessToken),
          getMyOrganizationMembership(accessToken),
        ]);

        if (isMounted) {
          setProjects(projectData);
          setRole(membership.role);
        }
      } catch (err) {
        if (isMounted) setError(err.message);
      } finally {
        if (isMounted) setIsLoading(false);
      }
    }

    loadProjects();

    return () => {
      isMounted = false;
    };
  }, [accessToken]);

  const filteredProjects = useMemo(() => {
    const query = search.trim().toLowerCase();

    return projects.filter((project) => {
      const matchesSearch =
        project.name.toLowerCase().includes(query) || project.slug.toLowerCase().includes(query);

      const matchesStatus = statusFilter === 'all' || project.status === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [projects, search, statusFilter]);

  function handleNameChange(value) {
    setName(value);

    if (!slugTouched) {
      setSlug(makeSlug(value));
    }
  }

  function resetForm() {
    setName('');
    setSlug('');
    setDescription('');
    setSlugTouched(false);
    setShowForm(false);
  }

  async function handleCreateProject(event) {
    event.preventDefault();
    setError('');
    setIsSubmitting(true);

    try {
      const project = await createProject(
        {
          name: name.trim(),
          slug: slug.trim().toLowerCase(),
          description: description.trim(),
        },
        accessToken
      );

      setProjects((current) => [project, ...current]);
      resetForm();
      setStatusFilter('all');
      setSearch('');
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isLoading) {
    return (
      <main className="dashboard-loading">
        <div className="dashboard-spinner" />
        <p>Loading your projects...</p>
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

          {user?.is_platform_admin && (
            <>
              <p className="sidebar-label sidebar-label-spaced">ADMINISTRATION</p>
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
            <span>{role || 'Workspace Member'}</span>
          </div>
          <button className="logout-button" onClick={logout} aria-label="Log out" title="Log out">
            ↗
          </button>
        </div>
      </aside>

      <main className="dashboard-main projects-main">
        <header className="projects-header">
          <div>
            <p className="dashboard-eyebrow">WORKSPACE</p>
            <h1>Projects</h1>
            <p className="dashboard-subtitle">
              Organize work and keep track of your team's projects.
            </p>
          </div>

          {canCreateProject && (
            <button
              className="projects-primary-button"
              onClick={() => {
                setShowForm((current) => !current);
                setError('');
              }}
            >
              {showForm ? 'Cancel' : '+ New project'}
            </button>
          )}
        </header>

        {error && (
          <div className="projects-error" role="alert">
            {error}
          </div>
        )}

        {showForm && canCreateProject && (
          <section className="projects-form-panel">
            <div className="projects-section-heading">
              <h2>Create a project</h2>
              <p>Add a new project to your organization.</p>
            </div>

            <form onSubmit={handleCreateProject}>
              <div className="projects-form-grid">
                <div className="projects-field">
                  <label htmlFor="project-name">Project name</label>
                  <input
                    id="project-name"
                    value={name}
                    onChange={(event) => handleNameChange(event.target.value)}
                    placeholder="Website redesign"
                    minLength={2}
                    maxLength={150}
                    required
                  />
                </div>

                <div className="projects-field">
                  <label htmlFor="project-slug">Project slug</label>
                  <input
                    id="project-slug"
                    value={slug}
                    onChange={(event) => {
                      setSlugTouched(true);
                      setSlug(makeSlug(event.target.value));
                    }}
                    placeholder="website-redesign"
                    minLength={3}
                    maxLength={100}
                    pattern="[a-z0-9]+(-[a-z0-9]+)*"
                    title="Use lowercase letters, numbers, and single hyphens."
                    required
                  />
                </div>

                <div className="projects-field projects-description-field">
                  <label htmlFor="project-description">
                    Description <span>(optional)</span>
                  </label>
                  <textarea
                    id="project-description"
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    placeholder="What is this project about?"
                    rows={3}
                  />
                </div>
              </div>

              <div className="projects-form-actions">
                <button
                  className="projects-secondary-button"
                  type="button"
                  onClick={resetForm}
                  disabled={isSubmitting}
                >
                  Cancel
                </button>
                <button className="projects-primary-button" type="submit" disabled={isSubmitting}>
                  {isSubmitting ? 'Creating...' : 'Create project'}
                </button>
              </div>
            </form>
          </section>
        )}

        <section className="projects-toolbar" aria-label="Project filters">
          <div className="projects-search">
            <span aria-hidden="true">⌕</span>
            <input
              type="search"
              aria-label="Search projects"
              placeholder="Search projects..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <div className="projects-filters" aria-label="Filter by status">
            {['all', 'active', 'archived'].map((status) => (
              <button
                key={status}
                className={statusFilter === status ? 'projects-filter active' : 'projects-filter'}
                onClick={() => setStatusFilter(status)}
                aria-pressed={statusFilter === status}
              >
                {status.charAt(0).toUpperCase() + status.slice(1)}
              </button>
            ))}
          </div>
        </section>

        <div className="projects-results-heading">
          <h2>Your projects</h2>
          <span>{filteredProjects.length} projects</span>
        </div>

        {filteredProjects.length === 0 ? (
          <section className="projects-empty">
            <div className="projects-empty-icon">▤</div>
            <h2>{projects.length === 0 ? 'No projects yet' : 'No matching projects'}</h2>
            <p>
              {projects.length === 0
                ? canCreateProject
                  ? 'Create your first project to start organizing work.'
                  : 'Projects assigned to you will appear here.'
                : 'Try changing your search or status filter.'}
            </p>
            {projects.length === 0 && canCreateProject && (
              <button className="projects-primary-button" onClick={() => setShowForm(true)}>
                + Create your first project
              </button>
            )}
          </section>
        ) : (
          <div className="projects-grid">
            {filteredProjects.map((project) => (
              <Link
                className="projects-card projects-card-link"
                key={project.id}
                to={`/projects/${project.id}`}
              >
                <div className="projects-card-top">
                  <div className="projects-card-mark">{project.name.charAt(0).toUpperCase()}</div>
                  <span className={`projects-status ${project.status}`}>
                    {project.status.replaceAll('_', ' ')}
                  </span>
                </div>

                <h3>{project.name}</h3>
                <p className="projects-card-slug">{project.slug}</p>
                <p className="projects-card-description">
                  {project.description || 'No description provided.'}
                </p>

                <div className="projects-card-footer">
                  <span>
                    Created{' '}
                    {new Intl.DateTimeFormat('en-IN', {
                      day: 'numeric',
                      month: 'short',
                      year: 'numeric',
                    }).format(new Date(project.created_at))}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default ProjectsPage;
