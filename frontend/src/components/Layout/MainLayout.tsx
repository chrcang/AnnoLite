import { Outlet, useNavigate, NavLink } from 'react-router-dom'
import { useAuthStore } from '../../stores/authStore'
import { ROUTES } from '../../router'

export default function MainLayout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate(ROUTES.LOGIN)
  }

  const isAdmin = user?.role === 'admin'

  const navItems: Array<{ label: string; path: string; end?: boolean }> = isAdmin
    ? [
        { label: '项目管理', path: ROUTES.ADMIN_PROJECTS, end: true },
        { label: '用户管理', path: ROUTES.ADMIN_USERS },
      ]
    : [
        { label: '我的任务', path: ROUTES.ANNOTATOR_PROJECTS },
      ]

  return (
    <>
      <style>{`
        .ml {
          min-height: 100vh;
          background: #f1f5f9;
          background-image: radial-gradient(ellipse 80% 60% at 50% 40%, rgba(99,102,241,0.04), transparent);
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
        }
        .ml-top {
          display: flex; align-items: center; justify-content: space-between;
          padding: 0 32px; height: 56px;
          background: #fff;
          border-bottom: 1px solid #e2e8f0;
          box-shadow: 0 1px 3px rgba(0,0,0,0.03);
          position: sticky; top: 0; z-index: 100;
        }
        .ml-top-left { display: flex; align-items: center; gap: 28px; }
        .ml-brand {
          display: flex; align-items: center; gap: 10px;
          text-decoration: none;
        }
        .ml-logo {
          width: 30px; height: 30px; border-radius: 8px;
          background: #4f46e5;
          display: flex; align-items: center; justify-content: center;
        }
        .ml-brand-text {
          font-size: 15px; font-weight: 700; color: #0f172a;
          letter-spacing: -.02em;
        }
        .ml-nav { display: flex; gap: 4px; }
        .ml-nav a {
          padding: 6px 14px; border-radius: 8px;
          font-size: 14px; font-weight: 500;
          color: #64748b; text-decoration: none;
          transition: background .15s, color .15s;
        }
        .ml-nav a:hover { background: #f1f5f9; color: #334155; }
        .ml-nav a.active {
          background: #eef2ff; color: #4338ca;
        }
        .ml-top-right { display: flex; align-items: center; gap: 14px; }
        .ml-user {
          font-size: 13px; color: #64748b;
        }
        .ml-user strong { color: #334155; font-weight: 600; }
        .ml-logout {
          padding: 5px 14px; border: none; border-radius: 8px;
          background: #f1f5f9; color: #64748b;
          font-size: 13px; cursor: pointer;
          transition: background .15s, color .15s;
        }
        .ml-logout:hover { background: #fef2f2; color: #dc2626; }
        .ml-body {
          max-width: 1200px; margin: 0 auto;
          padding: 28px 32px;
        }
        @media (max-width: 640px) {
          .ml-top { padding: 0 16px; }
          .ml-top-left { gap: 14px; }
          .ml-brand-text { display: none; }
          .ml-body { padding: 20px 16px; }
          .ml-user { display: none; }
        }
      `}</style>

      <div className="ml">
        <header className="ml-top">
          <div className="ml-top-left">
            <div className="ml-brand">
              <div className="ml-logo">
                <svg width="18" height="18" viewBox="0 0 28 28" fill="none">
                  <path d="M6 14h4l3-7 4 14 3-7h2" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
              <span className="ml-brand-text">AnnoLite</span>
            </div>
            <nav className="ml-nav">
              {navItems.map(item => (
                <NavLink key={item.path} to={item.path} end={item.end} className={({ isActive }) => isActive ? 'active' : ''}>
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>
          <div className="ml-top-right">
            <span className="ml-user">
              <strong>{user?.display_name || user?.username}</strong>
              {' '}{isAdmin ? '管理员' : '标注员'}
            </span>
            <button className="ml-logout" onClick={handleLogout}>退出</button>
          </div>
        </header>
        <main className="ml-body">
          <Outlet />
        </main>
      </div>
    </>
  )
}
