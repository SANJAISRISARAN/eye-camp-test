import { NavLink } from 'react-router-dom';
import {
  CalendarDays,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
  ScanEye,
  Settings,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react';
import { NAV_ITEMS } from '../../constants/navigation';
import { APP_CONFIG } from '../../constants/config';
import { useAuth } from '../../hooks/useAuth';
import logo from '../../assets/logo.png';

const ICON_MAP = {
  LayoutDashboard,
  Users,
  ScanEye,
  History,
  CalendarDays,
  FileText,
  Settings,
  ShieldCheck,
};

function getInitials(name, email) {
  const source = (name || email || 'U').trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  return source.slice(0, 2).toUpperCase();
}

export default function Sidebar({ open, onClose, collapsed, onToggleCollapse }) {
  const { profile, role, signOut } = useAuth();
  const visibleItems = NAV_ITEMS.filter((item) => item.roles.includes(role));
  const initials = getInitials(profile?.full_name, profile?.email);

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-[#E2E8F0] bg-white transition-all duration-200 lg:static lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        } ${collapsed ? 'w-[60px]' : 'w-56'}`}
      >
        {/* Brand */}
        <div className="flex h-12 shrink-0 items-center justify-between border-b border-[#E2E8F0] px-3">
          <div className="flex min-w-0 items-center gap-2.5">
            <img
              src={logo}
              alt="RetinaScreen AI"
              className="h-7 w-7 shrink-0 rounded-md object-cover"
            />
            {!collapsed && (
              <span className="truncate text-[13px] font-semibold tracking-tight text-[#172554]">
                {APP_CONFIG.appName}
              </span>
            )}
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1 text-[#64748B] hover:bg-slate-100 lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-4 w-4" />
          </button>

          {!collapsed && (
            <button
              type="button"
              onClick={onToggleCollapse}
              className="hidden rounded-md p-1 text-[#64748B] hover:bg-slate-100 hover:text-[#0F172A] lg:inline-flex"
              aria-label="Collapse sidebar"
              title="Collapse sidebar"
            >
              <PanelLeftClose className="h-4 w-4" />
            </button>
          )}
        </div>

        {collapsed && (
          <div className="hidden justify-center border-b border-[#E2E8F0] py-1.5 lg:flex">
            <button
              type="button"
              onClick={onToggleCollapse}
              className="rounded-md p-1.5 text-[#64748B] hover:bg-slate-100 hover:text-[#0F172A]"
              aria-label="Expand sidebar"
              title="Expand sidebar"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Navigation */}
        <nav className="flex-1 space-y-0.5 overflow-y-auto px-2 py-3" aria-label="Main navigation">
          {visibleItems.map((item) => {
            const Icon = ICON_MAP[item.icon] || LayoutDashboard;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={onClose}
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `flex items-center rounded-md px-2.5 py-2 text-[13px] font-medium transition-colors ${
                    collapsed ? 'justify-center' : 'gap-2.5'
                  } ${
                    isActive
                      ? 'bg-blue-50 text-[#2563EB]'
                      : 'text-[#475569] hover:bg-slate-50 hover:text-[#0F172A]'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" strokeWidth={1.8} aria-hidden="true" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>

        {/* User Profile & Logout */}
        <div className="border-t border-[#E2E8F0] p-2">
          {!collapsed ? (
            <div className="flex items-center gap-2.5 rounded-md px-2 py-2">
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#172554] text-[11px] font-semibold text-white">
                {initials}
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-[#0F172A]">
                  {profile?.full_name || profile?.email || 'Clinician'}
                </p>
                <p className="truncate text-[11px] capitalize text-[#64748B]">{role}</p>
              </div>
              <button
                type="button"
                onClick={signOut}
                title="Sign out"
                aria-label="Sign out"
                className="rounded-md p-1.5 text-[#64748B] hover:bg-slate-100 hover:text-[#DC2626]"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-1.5 py-1">
              <div
                className="flex h-7 w-7 items-center justify-center rounded-full bg-[#172554] text-[11px] font-semibold text-white"
                title={profile?.full_name || profile?.email || 'Clinician'}
              >
                {initials}
              </div>
              <button
                type="button"
                onClick={signOut}
                title="Sign out"
                aria-label="Sign out"
                className="rounded-md p-1.5 text-[#64748B] hover:bg-slate-100 hover:text-[#DC2626]"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}
