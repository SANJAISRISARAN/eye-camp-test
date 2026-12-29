export const NAV_ITEMS = [
  { label: 'Overview', to: '/dashboard', icon: 'LayoutDashboard', roles: ['doctor', 'admin'] },
  { label: 'Patients', to: '/patients', icon: 'Users', roles: ['doctor', 'admin'] },
  { label: 'AI Screening', to: '/screening', icon: 'ScanEye', roles: ['doctor', 'admin'] },
  {
    label: 'Screening History',
    to: '/screening-history',
    icon: 'History',
    roles: ['doctor', 'admin'],
  },
  { label: 'Appointments', to: '/appointments', icon: 'CalendarDays', roles: ['doctor', 'admin'] },
  { label: 'Reports', to: '/reports', icon: 'FileText', roles: ['doctor', 'admin'] },
  { label: 'Settings', to: '/settings', icon: 'Settings', roles: ['doctor', 'admin'] },
  { label: 'Admin Console', to: '/admin', icon: 'ShieldCheck', roles: ['admin'] },
];

export const ROUTE_TITLES = {
  '/dashboard': 'Overview',
  '/patients': 'Patients',
  '/screening-history': 'Screening History',
  '/history': 'Screening History',
  '/screening': 'AI Screening',
  '/appointments': 'Appointments',
  '/reports': 'Reports',
  '/settings': 'Settings',
  '/admin': 'Admin Console',
};
