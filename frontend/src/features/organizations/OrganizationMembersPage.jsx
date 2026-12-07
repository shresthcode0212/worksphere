import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import {
  addOrganizationMember,
  getCurrentOrganizationMembership,
  getOrganizationMembers,
} from '../../services/organizations';
import './OrganizationMembersPage.css';

function OrganizationMembersPage() {
  const { accessToken } = useAuth();

  const [membership, setMembership] = useState(null);
  const [members, setMembers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('employee');

  useEffect(() => {
    let cancelled = false;

    async function loadMembers() {
      try {
        const currentMembership = await getCurrentOrganizationMembership(accessToken);

        if (cancelled) return;

        setMembership(currentMembership);

        if (currentMembership.role === 'employee') {
          setMembers([]);
          return;
        }

        const result = await getOrganizationMembers(accessToken);

        if (!cancelled) {
          setMembers(result);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err.status === 403
              ? 'Your account does not have an active organization membership.'
              : err.message || 'Unable to load organization members.'
          );
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    loadMembers();

    return () => {
      cancelled = true;
    };
  }, [accessToken]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError('');
    setSuccess('');
    setIsSubmitting(true);

    try {
      const newMember = await addOrganizationMember({ email: email.trim(), role }, accessToken);

      setMembers((currentMembers) => [...currentMembers, newMember]);
      setEmail('');
      setRole('employee');
      setSuccess(`${newMember.full_name} was added successfully.`);
    } catch (err) {
      setError(err.message || 'Unable to add this member.');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="organization-members-page">
      <header className="organization-members-header">
        <div>
          <Link className="organization-members-back" to="/dashboard">
            ← Back to dashboard
          </Link>
          <p className="organization-members-eyebrow">WORKSPACE MANAGEMENT</p>
          <h1>Organization members</h1>
          <p className="organization-members-description">
            View your team and manage organization membership.
          </p>
        </div>
      </header>

      {error && (
        <div className="organization-members-alert error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="organization-members-alert success" role="status">
          {success}
        </div>
      )}

      {isLoading ? (
        <section className="organization-members-panel">
          <p className="organization-members-message">Loading members...</p>
        </section>
      ) : !membership ? (
        <section className="organization-members-panel">
          <h2>No active organization</h2>
          <p className="organization-members-message">
            You are not currently a member of an active organization. Contact your platform
            administrator.
          </p>
        </section>
      ) : membership.role === 'employee' ? (
        <section className="organization-members-panel">
          <h2>Member management unavailable</h2>
          <p className="organization-members-message">
            Your current role is Employee. Only organization administrators and managers can view
            the member directory.
          </p>
        </section>
      ) : (
        <>
          {membership.role === 'admin' && (
            <section className="organization-members-panel">
              <div className="organization-members-section-heading">
                <div>
                  <h2>Add a member</h2>
                  <p>Add an existing active WorkSphere user to your organization.</p>
                </div>
                <span className="organization-members-role">Administrator</span>
              </div>

              <form className="organization-members-form" onSubmit={handleSubmit}>
                <label htmlFor="member-email">User email address</label>
                <input
                  id="member-email"
                  type="email"
                  placeholder="person@example.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />

                <label htmlFor="member-role">Organization role</label>
                <select
                  id="member-role"
                  value={role}
                  onChange={(event) => setRole(event.target.value)}
                >
                  <option value="employee">Employee</option>
                  <option value="manager">Manager</option>
                </select>

                <button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? 'Adding member...' : 'Add member'}
                </button>
              </form>

              <p className="organization-members-hint">
                The user must already have an active WorkSphere account and must not belong to
                another active organization.
              </p>
            </section>
          )}

          <section className="organization-members-panel">
            <div className="organization-members-section-heading">
              <div>
                <h2>Team directory</h2>
                <p>{members.length} active members</p>
              </div>
              <span className="organization-members-role">
                {membership.role === 'admin' ? 'Administrator' : 'Manager'}
              </span>
            </div>

            {members.length === 0 ? (
              <p className="organization-members-message">No active members found.</p>
            ) : (
              <div className="organization-members-table-wrapper">
                <table className="organization-members-table">
                  <thead>
                    <tr>
                      <th>Name</th>
                      <th>Email</th>
                      <th>Role</th>
                    </tr>
                  </thead>
                  <tbody>
                    {members.map((member) => (
                      <tr key={member.user_id}>
                        <td>
                          <strong>{member.full_name}</strong>
                        </td>
                        <td>{member.email}</td>
                        <td>
                          <span className={`organization-member-role ${member.role}`}>
                            {member.role}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}

export default OrganizationMembersPage;
