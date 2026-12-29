import { Menu } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import { ROUTE_TITLES } from '../../constants/navigation';

export default function Topbar({ onOpenMenu }) {
  const { pathname } = useLocation();

  const matchedKey = Object.keys(ROUTE_TITLES).find(
    (key) => pathname === key || pathname.startsWith(`${key}/`)
  );
  const pageTitle = matchedKey ? ROUTE_TITLES[matchedKey] : 'RetinaScreen AI';

  return (
    <header className="sticky top-0 z-20 flex h-12 shrink-0 items-center border-b border-[#E2E8F0] bg-white px-4 sm:px-6">
      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={onOpenMenu}
          className="rounded-md p-1.5 text-[#64748B] hover:bg-slate-100 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-4 w-4" />
        </button>
        <span className="text-[13px] font-medium text-[#0F172A]">{pageTitle}</span>
      </div>
    </header>
  );
}
