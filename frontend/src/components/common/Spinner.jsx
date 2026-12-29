export default function Spinner({ label = 'Loading...' }) {
  return (
    <div className="flex items-center gap-2.5 text-sm text-slate-600">
      <span
        className="h-4 w-4 animate-spin rounded-full border-2 border-clinical-600 border-t-transparent"
        aria-hidden="true"
      />
      <span>{label}</span>
    </div>
  );
}
