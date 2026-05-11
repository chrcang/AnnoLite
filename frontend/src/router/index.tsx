export const ROUTES = {
  ROOT: '/',
  LOGIN: '/login',
  LOGIN_EXPIRED: '/login?expired=1',
  ADMIN_ROOT: '/admin',
  ADMIN_PROJECTS: '/admin/projects',
  ADMIN_PROJECT_NEW: '/admin/projects/new',
  ADMIN_PROJECT_DETAIL: (id: number) => `/admin/projects/${id}`,
  ADMIN_PROJECT_UPLOAD: (id: number) => `/admin/projects/${id}/upload`,
  ADMIN_PROJECT_STATS: (id: number) => `/admin/projects/${id}/stats`,
  ADMIN_USERS: '/admin/users',
  ANNOTATOR_ROOT: '/annotator',
  ANNOTATOR_PROJECTS: '/annotator/projects',
  ANNOTATOR_WORKSPACE: (id: number) => `/annotator/projects/${id}/workspace`,
  ANNOTATOR_HISTORY: (id: number) => `/annotator/projects/${id}/history`,
  ANNOTATOR_STATS: (id: number) => `/annotator/projects/${id}/stats`,
}

export function getRoleHomeRoute(role?: string) {
  return role === 'admin' ? ROUTES.ADMIN_PROJECTS : ROUTES.ANNOTATOR_PROJECTS
}
