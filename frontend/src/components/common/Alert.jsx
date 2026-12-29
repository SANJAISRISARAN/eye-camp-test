import { AlertCircle, AlertTriangle, CheckCircle2, Info } from 'lucide-react';

const STYLES = {
  info: {
    wrap: 'border-blue-200 bg-blue-50/60 text-[#172554]',
    icon: Info,
    iconColor: 'text-[#2563EB]',
  },
  success: {
    wrap: 'border-emerald-200 bg-emerald-50/70 text-emerald-950',
    icon: CheckCircle2,
    iconColor: 'text-[#16A34A]',
  },
  warning: {
    wrap: 'border-amber-200 bg-amber-50/70 text-amber-950',
    icon: AlertTriangle,
    iconColor: 'text-[#D97706]',
  },
  error: {
    wrap: 'border-red-200 bg-red-50/70 text-red-950',
    icon: AlertCircle,
    iconColor: 'text-[#DC2626]',
  },
};

export default function Alert({ variant = 'info', title, children, className = '' }) {
  const cfg = STYLES[variant] || STYLES.info;
  const Icon = cfg.icon;
  return (
    <div
      role="alert"
      className={`flex gap-2.5 rounded-lg border px-3.5 py-2.5 text-[13px] ${cfg.wrap} ${className}`}
    >
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${cfg.iconColor}`} aria-hidden="true" />
      <div className="min-w-0 flex-1 leading-relaxed">
        {title && <p className="text-xs font-semibold">{title}</p>}
        <div className={title ? 'mt-0.5 text-xs opacity-90' : 'text-xs'}>{children}</div>
      </div>
    </div>
  );
}
