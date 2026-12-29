import { getDRClassById } from '../../constants/drClasses';

export function DRGradeBadge({ grade }) {
  const meta = getDRClassById(grade);
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border px-2 py-0.5 text-[11px] font-medium ${meta.badgeClass}`}
    >
      <span
        className="h-1.5 w-1.5 rounded-full"
        style={{ backgroundColor: meta.color }}
        aria-hidden="true"
      />
      {meta.displayLabel}
    </span>
  );
}

export default function Badge({ children, variant = 'neutral', className = '' }) {
  const variants = {
    neutral: 'border-[#E2E8F0] bg-slate-50 text-[#475569]',
    blue: 'border-blue-200 bg-blue-50 text-[#1d4ed8]',
    green: 'border-emerald-200 bg-emerald-50 text-[#15803d]',
    amber: 'border-amber-200 bg-amber-50 text-[#b45309]',
    red: 'border-red-200 bg-red-50 text-[#b91c1c]',
  };
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-md border px-2 py-0.5 text-[11px] font-medium ${variants[variant] || variants.neutral} ${className}`}
    >
      {children}
    </span>
  );
}
