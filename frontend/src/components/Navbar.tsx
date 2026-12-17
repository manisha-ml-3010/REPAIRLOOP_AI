import { useState } from 'react';
import { Menu, X } from 'lucide-react';

interface NavbarProps {
  onNavigateSection: (sectionId: string) => void;
  backendOnline: boolean;
}

const NAV_ITEMS = [
  { id: 'hero', label: 'Platform' },
  { id: 'how-it-works', label: 'How It Works' },
  { id: 'technology', label: 'Technology' },
  { id: 'sustainability', label: 'Sustainability' },
];

export function Navbar({ onNavigateSection, backendOnline }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleNav = (id: string) => {
    setMobileOpen(false);
    onNavigateSection(id);
  };

  return (
    <header className="no-print fixed top-4 left-0 right-0 z-40 mx-auto max-w-7xl px-4 sm:px-6">
      <nav
        aria-label="Primary Navigation"
        className="flex items-center justify-between rounded-2xl border border-white/12 bg-charcoal/80 px-4 py-2.5 text-ivory shadow-[0_12px_40px_rgba(0,0,0,0.45)] backdrop-blur-xl sm:px-6"
      >
        {/* Left: Brand & Tagline */}
        <button
          type="button"
          onClick={() => handleNav('hero')}
          className="flex items-center gap-3 text-left cursor-pointer"
        >
          <img
            src="/logo.jpg"
            alt="RepairLoop AI logo"
            className="h-9 w-9 rounded-xl border border-emerald/35 object-cover shadow-inner"
          />
          <div>
            <p className="font-display text-sm font-bold tracking-wide text-ivory">
              RepairLoop AI
            </p>
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-sage">
              Circular Intelligence
            </p>
          </div>
        </button>

        {/* Center: Navigation Links */}
        <div className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => handleNav(item.id)}
              className="rounded-lg px-3 py-1.5 text-xs font-medium text-ivory/75 transition hover:bg-white/8 hover:text-ivory cursor-pointer"
            >
              {item.label}
            </button>
          ))}
        </div>

        {/* Right: Status, Dashboard, Analyze CTA */}
        <div className="hidden items-center gap-2.5 md:flex">
          <span
            className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-2.5 py-1 font-mono text-[10px] text-sage"
            title={backendOnline ? 'FastAPI Backend Reachable' : 'FastAPI Offline — Instant Demo Ready'}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                backendOnline ? 'bg-emerald animate-pulse' : 'bg-copper'
              }`}
            />
            {backendOnline ? 'API LIVE' : 'DEMO READY'}
          </span>

          <button
            type="button"
            onClick={() => handleNav('dashboard')}
            className="rounded-xl border border-white/12 bg-white/5 px-3.5 py-2 font-display text-xs font-semibold text-ivory transition hover:bg-white/10 cursor-pointer"
          >
            Dashboard
          </button>

          <button
            type="button"
            onClick={() => handleNav('workspace')}
            className="rounded-xl bg-emerald px-4 py-2 font-display text-xs font-bold text-charcoal shadow-md transition hover:brightness-110 cursor-pointer"
          >
            Analyze Device
          </button>
        </div>

        {/* Mobile Toggle */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          className="rounded-lg border border-white/12 p-2 text-ivory md:hidden cursor-pointer"
        >
          {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </nav>

      {/* Mobile Menu Drawer */}
      {mobileOpen && (
        <div className="mt-2 rounded-2xl border border-white/12 bg-charcoal/95 p-4 text-ivory shadow-2xl backdrop-blur-xl md:hidden">
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNav(item.id)}
                className="rounded-lg px-3 py-2 text-left text-sm font-medium text-ivory/85 hover:bg-white/8"
              >
                {item.label}
              </button>
            ))}
            <div className="mt-2 grid grid-cols-2 gap-2 border-t border-white/10 pt-3">
              <button
                type="button"
                onClick={() => handleNav('dashboard')}
                className="rounded-xl border border-white/15 py-2 text-xs font-semibold text-ivory"
              >
                Dashboard
              </button>
              <button
                type="button"
                onClick={() => handleNav('workspace')}
                className="rounded-xl bg-emerald py-2 text-xs font-bold text-charcoal"
              >
                Analyze Device
              </button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
