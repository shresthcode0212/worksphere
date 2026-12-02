import { apiRequest } from '../lib/api';

export function createOrganization(
  { name, slug, admin_email },
  accessToken,
) {
  return apiRequest('/organizations', {
    method: 'POST',
    token: accessToken,
    body: { name, slug, admin_email },
  });
}