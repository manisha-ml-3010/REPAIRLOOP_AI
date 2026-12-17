import { useEffect, useState } from 'react';
import {
  BookOpen,
  Building2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Recycle,
  Search,
} from 'lucide-react';
import { repairLoopApi } from '../services/api';
import type {
  CompatibilityStatus,
  GuideRecord,
  PartRecord,
  ServiceResourceRecord,
} from '../types/repairloop';

interface KnowledgeExplorerProps {
  defaultQuery?: string;
  backendOnline: boolean;
}

type TabKey = 'parts' | 'guides' | 'services' | 'recycling';

const COMPAT_BADGES: Record<CompatibilityStatus, string> = {
  verified: 'border-emerald/40 bg-emerald/15 text-emerald',
  likely: 'border-copper/40 bg-copper/20 text-copper',
  unknown: 'border-white/15 bg-white/5 text-softgray',
  incompatible: 'border-red-400/40 bg-red-950/60 text-red-300',
};

export function KnowledgeExplorer({
  defaultQuery = '',
  backendOnline,
}: KnowledgeExplorerProps) {
  const [activeTab, setActiveTab] = useState<TabKey>('parts');
  const [query, setQuery] = useState(defaultQuery);
  const [compatFilter, setCompatFilter] = useState<string>('all');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const [parts, setParts] = useState<PartRecord[]>([]);
  const [guides, setGuides] = useState<GuideRecord[]>([]);
  const [services, setServices] = useState<ServiceResourceRecord[]>([]);
  const [fromLive, setFromLive] = useState(false);

  useEffect(() => {
    repairLoopApi
      .queryResources(query, backendOnline)
      .then((res) => {
        setParts(res.parts);
        setGuides(res.guides);
        setServices(res.services);
        setFromLive(res.fromLiveBackend);
      });
  }, [query, backendOnline]);

  const filteredParts =
    compatFilter === 'all'
      ? parts
      : parts.filter((p) => p.compatibility_status === compatFilter);

  const serviceCenters = services.filter((s) => s.resource_type === 'Service Center');
  const recyclingChannels = services.filter((s) => s.resource_type === 'Certified Recycling');

  const tabs: { id: TabKey; label: string; count: number; Icon: typeof Cpu }[] = [
    { id: 'parts', label: 'Compatible Parts', count: filteredParts.length, Icon: Cpu },
    { id: 'guides', label: 'Repair Guides', count: guides.length, Icon: BookOpen },
    { id: 'services', label: 'Service Resources', count: serviceCenters.length, Icon: Building2 },
    { id: 'recycling', label: 'Recycling Resources', count: recyclingChannels.length, Icon: Recycle },
  ];

  return (
    <section className="rounded-2xl border border-white/12 bg-surface p-6 text-ivory shadow-sm">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-emerald">
            VERIFIED KNOWLEDGE BASE EXPLORER
          </span>
          <h3 className="mt-1 font-display text-xl font-extrabold text-ivory">
            Parts, Repair Guides &amp; Circular Channels
          </h3>
          <p className="mt-1 text-xs text-sage">
            Grounded strictly in local CSV/Markdown records ({fromLive ? 'SQLite Live API' : 'Verified KB Catalog'}).
            Prices and compatibility are never invented.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-sage/60" />
            <input
              id="kb-search"
              name="kb_search"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search model, part, or guide…"
              className="rounded-xl border border-white/15 bg-charcoal-green py-2 pl-9 pr-3 text-xs text-ivory placeholder:text-softgray focus:border-emerald focus:bg-charcoal focus:outline-none"
            />
          </div>

          {activeTab === 'parts' && (
            <select
              id="kb-compat-filter"
              name="kb_compat_filter"
              value={compatFilter}
              onChange={(e) => setCompatFilter(e.target.value)}
              aria-label="Filter parts by compatibility status"
              className="rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-xs font-medium text-ivory focus:border-emerald focus:outline-none"
            >
              <option value="all">All Compatibility</option>
              <option value="verified">Verified Only</option>
              <option value="likely">Likely</option>
              <option value="unknown">Unknown</option>
              <option value="incompatible">Incompatible (Warning)</option>
            </select>
          )}
        </div>
      </div>

      {/* Category Tabs */}
      <div className="mt-4 flex flex-wrap gap-2">
        {tabs.map(({ id, label, count, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setActiveTab(id)}
            className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 font-display text-xs font-bold transition cursor-pointer ${
              activeTab === id
                ? 'bg-emerald text-charcoal'
                : 'border border-white/12 bg-charcoal-green text-sage hover:bg-surface-elevated hover:text-ivory'
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
            <span
              className={`rounded-full px-1.5 py-0.5 font-mono text-[10px] ${
                activeTab === id ? 'bg-charcoal/20 text-charcoal' : 'bg-white/10 text-ivory'
              }`}
            >
              {count}
            </span>
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="mt-5 grid grid-cols-1 gap-3.5 md:grid-cols-2">
        {activeTab === 'parts' &&
          filteredParts.map((part) => {
            const key = `part-${part.part_id}`;
            const isOpen = expandedId === key;
            return (
              <div
                key={key}
                className="rounded-xl border border-white/10 bg-surface-elevated p-4 transition hover:border-emerald/45"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h4 className="font-display text-sm font-bold text-ivory">{part.part_name}</h4>
                    <p className="mt-0.5 text-xs text-sage">
                      Device: <strong className="text-ivory">{part.device_model}</strong> ·{' '}
                      {part.price_value != null
                        ? `Est. ${part.price_value} ${part.currency}`
                        : 'Price unavailable'}
                    </p>
                  </div>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase ${
                      COMPAT_BADGES[part.compatibility_status]
                    }`}
                  >
                    {part.compatibility_status}
                  </span>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-sage/85">
                  <span className="font-mono break-all">
                    {part.source} · Checked {part.date_checked}
                  </span>
                  <button
                    type="button"
                    onClick={() => setExpandedId(isOpen ? null : key)}
                    className="inline-flex items-center gap-1 font-mono text-[10px] font-bold text-emerald cursor-pointer"
                  >
                    {isOpen ? 'Less' : 'Details'}
                    {isOpen ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                  </button>
                </div>

                {isOpen && (
                  <div className="mt-2.5 rounded-lg border border-white/10 bg-charcoal-green p-3 text-xs text-sage">
                    Supplier: <strong className="text-ivory">{part.supplier}</strong> · Record ID:{' '}
                    <span className="font-mono text-ivory">{String(part.part_id)}</span>
                  </div>
                )}
              </div>
            );
          })}

        {activeTab === 'guides' &&
          guides.map((guide) => {
            const key = `guide-${guide.guide_id}`;
            const isOpen = expandedId === key;
            return (
              <div
                key={key}
                className="rounded-xl border border-white/10 bg-surface-elevated p-4 transition hover:border-emerald/45"
              >
                <h4 className="font-display text-sm font-bold text-ivory">
                  {guide.device_model} — {guide.issue}
                </h4>
                <p className={`mt-1.5 text-xs leading-relaxed text-sage ${isOpen ? '' : 'line-clamp-2'}`}>
                  {guide.procedure_summary}
                </p>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-sage/85">
                  <span className="font-mono break-all">
                    {guide.source_url} · Checked {guide.date_checked}
                  </span>
                  <button
                    type="button"
                    onClick={() => setExpandedId(isOpen ? null : key)}
                    className="inline-flex items-center gap-1 font-mono text-[10px] font-bold text-emerald cursor-pointer"
                  >
                    {isOpen ? 'Collapse' : 'Read Steps'}
                  </button>
                </div>
              </div>
            );
          })}

        {(activeTab === 'services' || activeTab === 'recycling') &&
          (activeTab === 'services' ? serviceCenters : recyclingChannels).map((svc) => (
            <div
              key={svc.id}
              className="rounded-xl border border-white/10 bg-surface-elevated p-4"
            >
              <div className="flex items-center justify-between gap-2">
                <h4 className="font-display text-sm font-bold text-ivory">{svc.name}</h4>
                <span className="rounded-full border border-emerald/40 bg-emerald/15 px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase text-emerald">
                  {svc.verification_status}
                </span>
              </div>
              <p className="mt-1 text-xs font-medium text-copper">{svc.device_scope}</p>
              <p className="mt-1.5 text-xs leading-relaxed text-sage">{svc.guidance}</p>
              <p className="mt-2 break-all font-mono text-[10px] text-softgray">
                Source: {svc.source} · Checked {svc.date_checked}
              </p>
            </div>
          ))}

        {((activeTab === 'parts' && filteredParts.length === 0) ||
          (activeTab === 'guides' && guides.length === 0) ||
          (activeTab === 'services' && serviceCenters.length === 0) ||
          (activeTab === 'recycling' && recyclingChannels.length === 0)) && (
          <div className="col-span-full rounded-xl border border-dashed border-white/20 bg-charcoal-green p-8 text-center text-xs text-sage">
            No matching knowledge base records found for "{query}". Try clearing the search filter.
          </div>
        )}
      </div>
    </section>
  );
}
