export default function PageContainer({ title, description, actions, children, className = '' }) {
  return (
    <div className={`space-y-5 ${className}`}>
      {(title || description || actions) && (
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="min-w-0">
            {title && (
              <h1 className="text-xl font-semibold tracking-tight text-[#172554]">
                {title}
              </h1>
            )}
            {description && (
              <p className="mt-0.5 text-[13px] text-[#64748B]">{description}</p>
            )}
          </div>
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </div>
  );
}
