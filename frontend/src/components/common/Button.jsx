export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  type = 'button',
  loading = false,
  disabled = false,
  className = '',
  ...props
}) {
  const base =
    'inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#2563EB] disabled:cursor-not-allowed disabled:opacity-50';
  const variants = {
    primary: 'bg-[#2563EB] text-white hover:bg-[#1d4ed8] shadow-subtle',
    secondary: 'border border-[#E2E8F0] bg-white text-[#0F172A] hover:bg-slate-50 shadow-subtle',
    subtle: 'bg-blue-50 text-[#1d4ed8] hover:bg-blue-100',
    ghost: 'text-[#64748B] hover:bg-slate-100 hover:text-[#0F172A]',
    danger: 'bg-[#DC2626] text-white hover:bg-red-700 shadow-subtle',
  };
  const sizes = {
    sm: 'h-8 px-2.5 text-xs',
    md: 'h-9 px-3.5 text-[13px]',
    lg: 'h-10 px-4 text-sm',
  };

  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`${base} ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      {...props}
    >
      {loading && (
        <span
          className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent"
          aria-hidden="true"
        />
      )}
      {children}
    </button>
  );
}
