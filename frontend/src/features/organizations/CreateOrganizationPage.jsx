
import { useState } from 'react';
import { useAuth } from '../auth/useAuth';
import { createOrganization } from '../../services/organizations';
import './CreateOrganizationPage.css';

function CreateOrganizationPage() {
  const { accessToken } = useAuth();

  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [adminEmail, setAdminEmail] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();

    setError('');
    setSuccess(null);
    setIsSubmitting(true);

    try {
      const organization = await createOrganization(
        {
          name: name.trim(),
          slug: slug.trim().toLowerCase(),
          admin_email: adminEmail.trim().toLowerCase(),
        },
        accessToken,
      );

      setSuccess(organization);
      setName('');
      setSlug('');
      setAdminEmail('');
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="organization-page">
      <section className="organization-card">
        <div className="organization-brand">WorkSphere</div>

        <h1>Create organization</h1>
        <p className="organization-description">
          Set up a new organization and assign its initial administrator.
        </p>

        <form className="organization-form" onSubmit={handleSubmit}>
          <div className="organization-field">
            <label htmlFor="organization-name">Organization name</label>
            <input
              id="organization-name"
              type="text"
              placeholder="Example: Acme Technologies"
              minLength={2}
              maxLength={150}
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
            />
          </div>

          <div className="organization-field">
            <label htmlFor="organization-slug">Organization slug</label>
            <input
              id="organization-slug"
              type="text"
              placeholder="acme-technologies"
              minLength={3}
              maxLength={100}
              pattern="[a-z0-9]+(-[a-z0-9]+)*"
              title="Use lowercase letters, numbers, and single hyphens."
              value={slug}
              onChange={(event) => setSlug(event.target.value)}
              required
            />
            <small>
              Use lowercase letters, numbers, and hyphens only.
            </small>
          </div>

          <div className="organization-field">
            <label htmlFor="admin-email">
              Initial administrator email
            </label>
            <input
              id="admin-email"
              type="email"
              placeholder="admin@example.com"
              autoComplete="email"
              value={adminEmail}
              onChange={(event) => setAdminEmail(event.target.value)}
              required
            />
            <small>
              This person must already have a registered active account.
            </small>
          </div>

          {error && (
            <p className="organization-error" role="alert">
              {error}
            </p>
          )}

          {success && (
            <div className="organization-success" role="status">
              <strong>Organization created successfully.</strong>
              <p>Name: {success.name}</p>
              <p>Slug: {success.slug}</p>
            </div>
          )}

          <button
            className="organization-button"
            type="submit"
            disabled={isSubmitting}
          >
            {isSubmitting ? 'Creating...' : 'Create organization'}
          </button>
        </form>
      </section>
    </main>
  );
}

export default CreateOrganizationPage;
