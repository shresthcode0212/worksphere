import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';
import '../dashboard/DashboardPage.css';
import './SettingsPage.css';

function SettingsPage() {
  const { user, logout } = useAuth();

  const accountStatus = user?.is_active ? 'Active' : 'Inactive';
  const accountRole = user?.is_platform_admin ? 'Platform Administrator' : 'Workspace Member';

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
          <Link className="nav-link" to="/tasks">
            <span>✓</span> Tasks
          </Link>
          <Link className="nav-link active" to="/settings">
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
            <span>{accountRole}</span>
          </div>
          <button className="logout-button" onClick={logout} aria-label="Log out" title="Log out">
            ↗
          </button>
        </div>
      </aside>

      <main className="dashboard-main settings-main">
        <header className="settings-header">
          <p className="dashboard-eyebrow">PREFERENCES</p>
          <h1>Settings</h1>
          <p className="dashboard-subtitle">Manage your account information and security.</p>
        </header>

        <section className="settings-section">
          <div className="settings-section-heading">
            <div>
              <h2>Account information</h2>
              <p>Your WorkSphere account details.</p>
            </div>
            <span className="settings-avatar">
              {user?.full_name?.charAt(0)?.toUpperCase() || 'U'}
            </span>
          </div>

          <div className="settings-details">
            <div className="settings-field">
              <span>Full name</span>
              <strong>{user?.full_name || 'Not available'}</strong>
            </div>
            <div className="settings-field">
              <span>Email address</span>
              <strong>{user?.email || 'Not available'}</strong>
            </div>
            <div className="settings-field">
              <span>Account role</span>
              <strong>{accountRole}</strong>
            </div>
            <div className="settings-field">
              <span>Account status</span>
              <strong className={user?.is_active ? 'settings-active' : 'settings-inactive'}>
                {accountStatus}
              </strong>
            </div>
          </div>
        </section>

        <section className="settings-section">
          <div className="settings-section-heading">
            <div>
              <h2>Security</h2>
              <p>Information about protecting your account.</p>
            </div>
          </div>

          <div className="settings-security-row">
            <div>
              <strong>Password</strong>
              <p>Password changes are not currently available.</p>
            </div>
            <span className="settings-unavailable">Unavailable</span>
          </div>
        </section>

        <section className="settings-section settings-danger-section">
          <div>
            <h2>Session</h2>
            <p>Sign out of your WorkSphere account on this device.</p>
          </div>
          <button className="settings-logout-button" onClick={logout}>
            Log out
          </button>
        </section>
      </main>
    </div>
  );
}

export default SettingsPage;
