export default function LoadingState({ rows = 4, label = 'Loading...' }) {
  return (
    <div className="space-y-3 py-4" aria-busy="true" aria-label={label}>
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="flex animate-pulse items-center gap-4 px-4">
          <div className="h-3.5 w-1/4 rounded bg-slate-200/80" />
          <div className="h-3.5 w-1/3 rounded bg-slate-100" />
          <div className="h-3.5 w-1/6 rounded bg-slate-200/60" />
          <div className="ml-auto h-3.5 w-16 rounded bg-slate-100" />
        </div>
      ))}
    </div>
  );
}
