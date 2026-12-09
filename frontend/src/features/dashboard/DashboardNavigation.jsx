import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useAuth } from '../auth/useAuth';

function DashboardNavigation({
  activePage,
  showWorkspaceLinks = true,
  showMembers = true,
  showAllOrganizations = false,
  showCreateOrganization = true,
  roleLabel,
}) {
  const { user, logout } = useAuth();
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.key === 'Escape') {
        setIsMenuOpen(false);
      }
    }

    document.addEventListener('keydown', handleKeyDown);

    return () => document.removeEventListener('keydown', handleKeyDown);
  }, []);

  function closeMenu() {
    setIsMenuOpen(false);
  }

  function navLink(path, label, icon, page) {
    return (
      <Link
        className={`nav-link ${activePage === page ? 'active' : ''}`}
        to={path}
        onClick={closeMenu}
        aria-current={activePage === page ? 'page' : undefined}
      >
        <span>{icon}</span> {label}
      </Link>
    );
  }

  return (
    <>
      {isMenuOpen && (
        <button
          className="mobile-nav-backdrop"
          aria-label="Close navigation menu"
          onClick={closeMenu}
        />
      )}

      <aside className={`dashboard-sidebar ${isMenuOpen ? 'mobile-menu-open' : ''}`}>
        <div className="dashboard-nav-top">
          <Link className="dashboard-brand" to="/dashboard" onClick={closeMenu}>
            Work<span>Sphere</span>
          </Link>

          <button
            className="mobile-menu-toggle"
            type="button"
            aria-label={isMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={isMenuOpen}
            aria-controls="primary-navigation"
            onClick={() => setIsMenuOpen((current) => !current)}
          >
            <span />
            <span />
            <span />
          </button>
        </div>

        <nav id="primary-navigation" className="dashboard-nav" aria-label="Main navigation">
          {navLink('/dashboard', 'Overview', '▦', 'dashboard')}

          {showWorkspaceLinks && (
            <>
              {showMembers && navLink('/organization/members', 'Members', '♙', 'members')}

              {navLink('/projects', 'Projects', '▤', 'projects')}
              {navLink('/tasks', 'Tasks', '✓', 'tasks')}
            </>
          )}

          {navLink('/settings', 'Settings', '⚙', 'settings')}

          {user?.is_platform_admin && (
            <>
              {showAllOrganizations &&
                navLink('/organizations', 'All organizations', '▦', 'organizations')}

              {showCreateOrganization &&
                navLink('/organizations/new', 'Create organization', '＋', 'create-organization')}
            </>
          )}
        </nav>

        <div className="sidebar-user">
          <div className="user-avatar">{user?.full_name?.charAt(0)?.toUpperCase() || 'U'}</div>

          <div className="user-details">
            <strong>{user?.full_name}</strong>
            <span>
              {roleLabel || (user?.is_platform_admin ? 'Platform Admin' : 'Workspace Member')}
            </span>
          </div>

          <button className="logout-button" onClick={logout} aria-label="Log out" title="Log out">
            ↗
          </button>
        </div>
      </aside>
    </>
  );
}

export default DashboardNavigation;
