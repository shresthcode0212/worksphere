import { apiRequest } from '../lib/api';

export function getOrganizations(accessToken) {
  return apiRequest('/organizations', {
    token: accessToken,
  });
}

export function createOrganization({ name, slug, admin_email }, accessToken) {
  return apiRequest('/organizations', {
    method: 'POST',
    token: accessToken,
    body: { name, slug, admin_email },
  });
}

export function getCurrentOrganizationMembership(accessToken) {
  return apiRequest('/organizations/me/membership', {
    token: accessToken,
  });
}

export function getOrganizationMembers(accessToken) {
  return apiRequest('/organizations/members', {
    token: accessToken,
  });
}

export function addOrganizationMember({ email, role }, accessToken) {
  return apiRequest('/organizations/members', {
    method: 'POST',
    token: accessToken,
    body: { email, role },
  });
}
export function searchEligibleOrganizationUsers(query, accessToken) {
  return apiRequest(`/organizations/members/search?q=${encodeURIComponent(query)}`, {
    token: accessToken,
  });
}
export function searchUsersForPlatformAssignment(organizationId, query, accessToken) {
  return apiRequest(
    `/organizations/${organizationId}/members/search?q=${encodeURIComponent(query)}`,
    {
      token: accessToken,
    }
  );
}

export function assignOrganizationMember(organizationId, { email, role }, accessToken) {
  return apiRequest(`/organizations/${organizationId}/members`, {
    method: 'POST',
    token: accessToken,
    body: { email, role },
  });
}
