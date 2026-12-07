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

export function getProject(projectId, accessToken) {
  return apiRequest(`/projects/${projectId}`, {
    token: accessToken,
  });
}

export function getProjectMembers(projectId, accessToken) {
  return apiRequest(`/projects/${projectId}/members`, {
    token: accessToken,
  });
}

export function getOrganizationMembers(accessToken) {
  return apiRequest('/organizations/members', {
    token: accessToken,
  });
}

export function assignProjectManager(projectId, userId, accessToken) {
  return apiRequest(`/projects/${projectId}/members`, {
    method: 'POST',
    token: accessToken,
    body: {
      user_id: userId,
      role: 'manager',
    },
  });
}
