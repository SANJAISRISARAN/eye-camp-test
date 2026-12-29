export default function Card({
  title,
  subtitle,
  action,
  children,
  className = '',
  bodyClass = 'p-4',
}) {
  return (
    <section className={`clinical-card ${className}`}>
      {(title || subtitle || action) && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] px-4 py-3">
          <div className="min-w-0">
            {title && <h2 className="text-[13px] font-semibold text-[#0F172A]">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-[#64748B]">{subtitle}</p>}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      <div className={bodyClass}>{children}</div>
    </section>
  );
}
