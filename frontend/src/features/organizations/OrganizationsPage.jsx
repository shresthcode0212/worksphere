import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import { getOrganizations } from '../../services/organizations';
import './OrganizationsPage.css';

function OrganizationsPage() {
  const { accessToken } = useAuth();

  const [organizations, setOrganizations] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    let isMounted = true;

    async function loadOrganizations() {
      setIsLoading(true);
      setError('');

      try {
        const result = await getOrganizations(accessToken);

        if (isMounted) {
          setOrganizations(result);
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message);
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    loadOrganizations();

    return () => {
      isMounted = false;
    };
  }, [accessToken]);

  const filteredOrganizations = organizations.filter((organization) => {
    const matchesSearch =
      organization.name.toLowerCase().includes(search.toLowerCase()) ||
      organization.slug.toLowerCase().includes(search.toLowerCase());

    const matchesStatus =
      statusFilter === 'all' ||
      (statusFilter === 'active' && organization.is_active) ||
      (statusFilter === 'inactive' && !organization.is_active);

    return matchesSearch && matchesStatus;
  });

  const activeCount = organizations.filter((organization) => organization.is_active).length;

  return (
    <main className="organizations-page">
      <header className="organizations-header">
        <div>
          <Link className="organizations-back-link" to="/dashboard">
            ← Back to dashboard
          </Link>
          <p className="organizations-eyebrow">PLATFORM ADMINISTRATION</p>
          <h1>Organizations</h1>
          <p className="organizations-description">
            Manage and monitor all organizations across WorkSphere.
          </p>
        </div>

        <Link className="organizations-create-button" to="/organizations/new">
          + Create organization
        </Link>
      </header>

      {error && (
        <div className="organizations-error" role="alert">
          {error}
        </div>
      )}

      {!isLoading && !error && (
        <section className="organizations-stats">
          <article className="organizations-stat-card">
            <span>Total organizations</span>
            <strong>{organizations.length}</strong>
          </article>

          <article className="organizations-stat-card">
            <span>Active organizations</span>
            <strong>{activeCount}</strong>
          </article>

          <article className="organizations-stat-card">
            <span>Inactive organizations</span>
            <strong>{organizations.length - activeCount}</strong>
          </article>
        </section>
      )}

      <section className="organizations-content">
        <div className="organizations-toolbar">
          <div>
            <h2>All organizations</h2>
            <p>View all registered platform organizations.</p>
          </div>

          <div className="organizations-filters">
            <input
              type="search"
              aria-label="Search organizations"
              placeholder="Search organizations..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            <select
              aria-label="Filter by status"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
            >
              <option value="all">All statuses</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
          </div>
        </div>

        {isLoading ? (
          <div className="organizations-message">Loading organizations...</div>
        ) : error ? (
          <div className="organizations-message">Unable to load organizations.</div>
        ) : filteredOrganizations.length === 0 ? (
          <div className="organizations-message">
            <h3>No organizations found</h3>
            <p>
              {organizations.length === 0
                ? 'Create your first organization to get started.'
                : 'Try changing your search or status filter.'}
            </p>
          </div>
        ) : (
          <div className="organizations-table-wrapper">
            <table className="organizations-table">
              <thead>
                <tr>
                  <th>Organization</th>
                  <th>Slug</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>

              <tbody>
                {filteredOrganizations.map((organization) => (
                  <tr key={organization.id}>
                    <td>
                      <strong>{organization.name}</strong>
                    </td>
                    <td>
                      <span className="organization-slug">{organization.slug}</span>
                    </td>
                    <td>
                      <span
                        className={`organization-status ${
                          organization.is_active ? 'active' : 'inactive'
                        }`}
                      >
                        {organization.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>
                      {new Intl.DateTimeFormat('en-IN', {
                        day: 'numeric',
                        month: 'short',
                        year: 'numeric',
                      }).format(new Date(organization.created_at))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}

export default OrganizationsPage;
