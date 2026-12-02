import { apiRequest } from '../lib/api';

export function getProjects(accessToken) {
  return apiRequest('/projects', {
    token: accessToken,
  });
}

export function getMyOrganizationMembership(accessToken) {
  return apiRequest('/organizations/me/membership', {
    token: accessToken,
  });
}

export function createProject({ name, slug, description }, accessToken) {
  return apiRequest('/projects', {
    method: 'POST',
    token: accessToken,
    body: {
      name,
      slug,
      description,
    },
  });
}
