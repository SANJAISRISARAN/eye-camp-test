import { Link } from 'react-router-dom';

export default function StatCard({
  label,
  value,
  helper,
  icon: Icon,
  accent = 'blue',
  to = null,
}) {
  const accentText = {
    blue: 'text-[#2563EB]',
    green: 'text-[#16A34A]',
    amber: 'text-[#D97706]',
    red: 'text-[#DC2626]',
    slate: 'text-[#64748B]',
  };

  const inner = (
    <div className="flex flex-col justify-between gap-2">
      <div className="flex items-center justify-between gap-2">
        <span className="truncate text-xs font-medium text-[#64748B]">{label}</span>
        {Icon && (
          <Icon
            className={`h-4 w-4 shrink-0 ${accentText[accent] || accentText.slate}`}
            aria-hidden="true"
          />
        )}
      </div>
      <div className="flex items-baseline gap-2">
        <span className="text-2xl font-semibold tabular-nums tracking-tight text-[#0F172A]">
          {value}
        </span>
      </div>
      {helper && <p className="truncate text-[11px] text-[#64748B]">{helper}</p>}
    </div>
  );

  if (to) {
    return (
      <Link
        to={to}
        className="clinical-card block px-4 py-3.5 transition-colors hover:border-slate-300 hover:bg-slate-50/40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#2563EB]"
      >
        {inner}
      </Link>
    );
  }

  return <div className="clinical-card px-4 py-3.5">{inner}</div>;
}
