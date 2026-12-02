import { apiRequest } from '../lib/api';

export async function getDashboardData(accessToken) {
  const projects = await apiRequest('/projects', {
    token: accessToken,
  });

  const taskGroups = await Promise.all(
    projects.map(async (project) => {
      const tasks = await apiRequest(`/projects/${project.id}/tasks`, { token: accessToken });

      return tasks.map((task) => ({
        ...task,
        project_name: project.name,
      }));
    })
  );

  return {
    projects,
    tasks: taskGroups.flat(),
  };
}
