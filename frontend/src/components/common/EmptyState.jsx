export default function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-[#E2E8F0] bg-white px-6 py-10 text-center">
      {Icon && (
        <div className="mb-2.5 flex h-9 w-9 items-center justify-center rounded-md border border-[#E2E8F0] bg-slate-50 text-[#64748B]">
          <Icon className="h-4 w-4" aria-hidden="true" />
        </div>
      )}
      <h3 className="text-[13px] font-semibold text-[#0F172A]">{title}</h3>
      {description && <p className="mt-1 max-w-sm text-xs text-[#64748B]">{description}</p>}
      {action && <div className="mt-3.5">{action}</div>}
    </div>
  );
}
