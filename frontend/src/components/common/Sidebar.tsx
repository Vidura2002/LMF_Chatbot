import { NavLink, useNavigate } from 'react-router-dom';
import {
  Bot, LayoutDashboard, Package, Clock, LogOut, User, Warehouse,
} from 'lucide-react';
import { useAuthStore } from '../../store/authStore';
import clsx from 'clsx';
import toast from 'react-hot-toast';

const NAV_ITEMS = [
  { to: '/dashboard',  icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/chat',       icon: Bot,             label: 'AI Assistant' },
  { to: '/inventory',  icon: Package,         label: 'Inventory' },
  { to: '/expiry',     icon: Clock,           label: 'Expiry Alerts' },
  { to: '/warehouses', icon: Warehouse,       label: 'Warehouses' },
];

const ROLE_BADGE_COLORS: Record<string, string> = {
  admin:   'bg-purple-500/20 text-purple-400',
  manager: 'bg-blue-500/20 text-blue-400',
  analyst: 'bg-emerald-500/20 text-emerald-400',
  viewer:  'bg-gray-500/20 text-gray-400',
};

export function Sidebar() {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    toast.success('Signed out');
    navigate('/login');
  };

  return (
    <aside className="w-64 bg-gray-900 border-r border-gray-800 flex flex-col h-screen">
      {/* Brand */}
      <div className="p-5 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center">
            <Bot className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <p className="text-sm font-bold text-white leading-none">Lanka Milk Foods</p>
            <p className="text-xs text-emerald-400 mt-0.5">AI Intelligence Platform</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-colors',
                isActive
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'text-gray-400 hover:text-white hover:bg-gray-800',
              )
            }
          >
            <Icon className="w-4 h-4 flex-shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* User profile */}
      <div className="p-4 border-t border-gray-800">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-8 h-8 rounded-xl bg-gray-700 flex items-center justify-center">
            <User className="w-4 h-4 text-gray-300" />
          </div>
          <div className="min-w-0">
            <p className="text-sm font-medium text-white truncate">{user?.fullName}</p>
            <span className={clsx(
              'text-xs rounded-full px-2 py-0.5 capitalize',
              ROLE_BADGE_COLORS[user?.role ?? 'viewer'],
            )}>
              {user?.role}
            </span>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-400 hover:text-red-400 hover:bg-red-500/10 rounded-xl transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </aside>
  );
}
