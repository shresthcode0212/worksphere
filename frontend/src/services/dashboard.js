import { apiRequest } from '../lib/api';

export async function getDashboardData(accessToken) {
  const [projects, activity] = await Promise.all([
    apiRequest('/projects', {
      token: accessToken,
    }),
    apiRequest('/activity?limit=10', {
      token: accessToken,
    }),
  ]);

  const taskGroups = await Promise.all(
    projects.map(async (project) => {
      const tasks = await apiRequest(`/projects/${project.id}/tasks`, {
        token: accessToken,
      });

      return tasks.map((task) => ({
        ...task,
        project_name: project.name,
      }));
    })
  );

  return {
    projects,
    tasks: taskGroups.flat(),
    activity,
  };
}
