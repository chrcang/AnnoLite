import { Routes, Route, Navigate, useNavigate } from 'react-router-dom'
import { useAuthStore } from './stores/authStore'
import LoginPage from './pages/LoginPage'
import MainLayout from './components/Layout/MainLayout'
import AdminProjectListPage from './pages/AdminProjectListPage'
import AdminProjectDetailPage from './pages/AdminProjectDetailPage'
import AdminUploadPage from './pages/AdminUploadPage'
import AdminUserManagementPage from './pages/AdminUserManagementPage'
import AnnotatorTaskListPage from './pages/AnnotatorTaskListPage'
import AnnotationWorkspacePage from './pages/AnnotationWorkspacePage'
import AnnotatorHistoryPage from './pages/AnnotatorHistoryPage'
import StatsDashboardPage from './pages/StatsDashboardPage'
import { useEffect } from 'react'
import { setUnauthorizedHandler } from './api/request'
import { ROUTES, getRoleHomeRoute } from './router'

function RootRedirect() {
  const { isAuthenticated, user, initializing } = useAuthStore()
  if (initializing) return <div role="status" style={{ textAlign: 'center', padding: 48, color: '#999' }}>加载中...</div>
  if (!isAuthenticated) return <Navigate to={ROUTES.LOGIN} replace />
  return <Navigate to={getRoleHomeRoute(user?.role)} replace />
}

function ProtectedRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
  const { isAuthenticated, user, initializing } = useAuthStore()
  if (initializing) return <div role="status" style={{ textAlign: 'center', padding: 48, color: '#999' }}>加载中...</div>
  if (!isAuthenticated || !user) return <Navigate to={ROUTES.LOGIN} replace />
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={getRoleHomeRoute(user.role)} replace />
  }
  return <>{children}</>
}

export default function App() {
  const init = useAuthStore((s) => s.init)
  const navigate = useNavigate()

  useEffect(() => {
    setUnauthorizedHandler(() => {
      navigate(ROUTES.LOGIN_EXPIRED)
    })
    return () => setUnauthorizedHandler(null)
  }, [navigate])

  useEffect(() => {
    init()
  }, [init])

  return (
    <Routes>
      <Route path={ROUTES.ROOT} element={<RootRedirect />} />
      <Route path={ROUTES.LOGIN} element={<LoginPage />} />
      <Route
        path={ROUTES.ADMIN_ROOT}
        element={
          <ProtectedRoute roles={['admin']}>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="projects" replace />} />
        <Route path="projects" element={<AdminProjectListPage />} />
        <Route path="projects/new" element={<AdminProjectDetailPage />} />
        <Route path="projects/:id" element={<AdminProjectDetailPage />} />
        <Route path="projects/:id/upload" element={<AdminUploadPage />} />
        <Route path="projects/:id/stats" element={<StatsDashboardPage />} />
        <Route path="users" element={<AdminUserManagementPage />} />
      </Route>
      <Route
        path={ROUTES.ANNOTATOR_ROOT}
        element={
          <ProtectedRoute roles={['annotator']}>
            <MainLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="projects" replace />} />
        <Route path="projects" element={<AnnotatorTaskListPage />} />
        <Route path="projects/:id/workspace" element={<AnnotationWorkspacePage />} />
        <Route path="projects/:id/history" element={<AnnotatorHistoryPage />} />
        <Route path="projects/:id/stats" element={<StatsDashboardPage />} />
      </Route>
      <Route path="*" element={<Navigate to={ROUTES.ROOT} replace />} />
    </Routes>
  )
}
