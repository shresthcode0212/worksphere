
import { apiRequest } from '../lib/api';

export function register({ full_name, email, password }) {
  return apiRequest('/auth/register', {
    method: 'POST',
    body: { full_name, email, password },
  });
}

export function login({ email, password }) {
  return apiRequest('/auth/login', {
    method: 'POST',
    body: { email, password },
  });
}

export function getCurrentUser(accessToken) {
  return apiRequest('/auth/me', {
    token: accessToken,
  });
}

export function refreshTokens() {
  return apiRequest('/auth/refresh', {
    method: 'POST',
  });
}

export function logout() {
  return apiRequest('/auth/logout', {
    method: 'POST',
  });
}