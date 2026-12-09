import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import {
  assignOrganizationMember,
  getOrganizations,
  searchUsersForPlatformAssignment,
} from '../../services/organizations';
import './OrganizationsPage.css';

function OrganizationsPage() {
  const { accessToken } = useAuth();

  const [organizations, setOrganizations] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [selectedOrganization, setSelectedOrganization] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [selectedUser, setSelectedUser] = useState(null);
  const [role, setRole] = useState('employee');
  const [isSearching, setIsSearching] = useState(false);
  const [isAssigning, setIsAssigning] = useState(false);
  const [assignmentError, setAssignmentError] = useState('');
  const [assignmentSuccess, setAssignmentSuccess] = useState('');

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

  useEffect(() => {
    if (!selectedOrganization || searchQuery.trim().length < 2 || selectedUser) {
      return;
    }

    let cancelled = false;

    const timeoutId = setTimeout(async () => {
      setIsSearching(true);

      try {
        const results = await searchUsersForPlatformAssignment(
          selectedOrganization.id,
          searchQuery.trim(),
          accessToken
        );

        if (!cancelled) {
          setSuggestions(results);
        }
      } catch (err) {
        if (!cancelled) {
          setSuggestions([]);
          setAssignmentError(err.message || 'Unable to search users.');
        }
      } finally {
        if (!cancelled) {
          setIsSearching(false);
        }
      }
    }, 300);

    return () => {
      cancelled = true;
      clearTimeout(timeoutId);
    };
  }, [selectedOrganization, searchQuery, selectedUser, accessToken]);
  function openAssignmentPanel(organization) {
    setSelectedOrganization(organization);
    setSearchQuery('');
    setSuggestions([]);
    setSelectedUser(null);
    setRole('employee');
    setAssignmentError('');
    setAssignmentSuccess('');
  }

  function closeAssignmentPanel() {
    setSelectedOrganization(null);
    setSearchQuery('');
    setSuggestions([]);
    setSelectedUser(null);
    setAssignmentError('');
    setAssignmentSuccess('');
  }

  async function handleAssignMember(event) {
    event.preventDefault();
    setAssignmentError('');
    setAssignmentSuccess('');

    if (!selectedUser) {
      setAssignmentError('Select a user from the search suggestions.');
      return;
    }

    setIsAssigning(true);

    try {
      await assignOrganizationMember(
        selectedOrganization.id,
        { email: selectedUser.email, role },
        accessToken
      );

      setAssignmentSuccess(
        `${selectedUser.full_name} was assigned to ${selectedOrganization.name}.`
      );
      setSearchQuery('');
      setSuggestions([]);
      setSelectedUser(null);
      setRole('employee');
    } catch (err) {
      setAssignmentError(err.message || 'Unable to assign this member.');
    } finally {
      setIsAssigning(false);
    }
  }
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
                  <th>Actions</th>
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
                    <td>
                      {organization.is_active && (
                        <button
                          type="button"
                          className="assign-member-button"
                          onClick={() => openAssignmentPanel(organization)}
                        >
                          <span className="assign-member-icon">+</span>
                          Assign member
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {selectedOrganization && (
          <div className="assignment-panel">
            <div className="assignment-panel-header">
              <div>
                <h2>Assign member</h2>
                <p>
                  Organization: <strong>{selectedOrganization.name}</strong>
                </p>
              </div>

              <button type="button" onClick={closeAssignmentPanel}>
                Close
              </button>
            </div>

            <form onSubmit={handleAssignMember}>
              <label htmlFor="user-search">Search existing users</label>

              <input
                id="user-search"
                type="search"
                placeholder="Enter name or email (minimum 2 characters)"
                value={searchQuery}
                onChange={(event) => {
                  setSearchQuery(event.target.value);
                  setSelectedUser(null);
                  setSuggestions([]);
                  setAssignmentError('');
                }}
              />

              {isSearching && <p>Searching users...</p>}

              {suggestions.length > 0 && (
                <ul className="assignment-suggestions">
                  {suggestions.map((user) => (
                    <li key={user.user_id}>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedUser(user);
                          setSearchQuery(`${user.full_name} (${user.email})`);
                          setSuggestions([]);
                          setAssignmentError('');
                        }}
                      >
                        <strong>{user.full_name}</strong>
                        <span>{user.email}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}

              {selectedUser && (
                <p>
                  Selected user: <strong>{selectedUser.full_name}</strong>
                </p>
              )}

              <label htmlFor="member-role">Organization role</label>

              <select
                id="member-role"
                value={role}
                onChange={(event) => setRole(event.target.value)}
              >
                <option value="manager">Manager</option>
                <option value="employee">Employee</option>
              </select>

              {assignmentError && (
                <p className="organizations-error" role="alert">
                  {assignmentError}
                </p>
              )}

              {assignmentSuccess && <p role="status">{assignmentSuccess}</p>}

              <button type="submit" disabled={isAssigning || !selectedUser}>
                {isAssigning ? 'Assigning...' : 'Assign member'}
              </button>
            </form>
          </div>
        )}
      </section>
    </main>
  );
}

export default OrganizationsPage;
