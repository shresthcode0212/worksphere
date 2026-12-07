import { apiRequest } from '../lib/api';

export function getProjectTasks(projectId, accessToken) {
  return apiRequest(`/projects/${projectId}/tasks`, {
    token: accessToken,
  });
}

export function createTask(projectId, taskData, accessToken) {
  return apiRequest(`/projects/${projectId}/tasks`, {
    method: 'POST',
    token: accessToken,
    body: taskData,
  });
}

export function updateTask(taskId, taskData, accessToken) {
  return apiRequest(`/projects/tasks/${taskId}`, {
    method: 'PATCH',
    token: accessToken,
    body: taskData,
  });
}

export function deleteTask(taskId, accessToken) {
  return apiRequest(`/projects/tasks/${taskId}`, {
    method: 'DELETE',
    token: accessToken,
  });
}
