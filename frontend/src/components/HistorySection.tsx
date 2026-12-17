import { useState } from 'react';
import {
  Calendar,
  Eye,
  FileText,
  Laptop,
  Search,
  Smartphone,
} from 'lucide-react';
import type { AnalysisResponse } from '../types/repairloop';

interface HistorySectionProps {
  history: AnalysisResponse[];
  activeId: string;
  onSelectAnalysis: (analysis: AnalysisResponse) => void;
  onExportPdf: (analysis: AnalysisResponse) => void;
}

export function HistorySection({
  history,
  activeId,
  onSelectAnalysis,
  onExportPdf,
}: HistorySectionProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [verdictFilter, setVerdictFilter] = useState('ALL');

  const filtered = history.filter((item) => {
    const matchesVerdict =
      verdictFilter === 'ALL' || item.final_recommendation === verdictFilter;
    const q = searchTerm.trim().toLowerCase();
    const matchesQuery =
      !q ||
      `${item.brand || ''} ${item.model || ''}`.toLowerCase().includes(q) ||
      (item.symptom_description || '').toLowerCase().includes(q) ||
      item.analysis_id.toLowerCase().includes(q);
    return matchesVerdict && matchesQuery;
  });

  return (
    <section className="rounded-2xl border border-white/12 bg-surface p-6 text-ivory shadow-sm">
      <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-4 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-emerald">
            ASSESSMENT HISTORY &amp; REPORTS
          </span>
          <h3 className="mt-1 font-display text-xl font-extrabold text-ivory">
            Previous Diagnostic Sessions ({history.length})
          </h3>
          <p className="mt-0.5 text-xs text-sage">
            Inspect any prior analysis in the dashboard or export its 1-page Technician Intake Sheet.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-sage/60" />
            <input
              id="history-search"
              name="history_search"
              type="search"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search history…"
              className="rounded-xl border border-white/15 bg-charcoal-green py-2 pl-9 pr-3 text-xs text-ivory placeholder:text-softgray focus:border-emerald focus:bg-charcoal focus:outline-none"
            />
          </div>

          <select
            id="history-verdict-filter"
            name="history_verdict_filter"
            value={verdictFilter}
            onChange={(e) => setVerdictFilter(e.target.value)}
            aria-label="Filter assessment history by verdict"
            className="rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-xs font-medium text-ivory focus:border-emerald focus:outline-none"
          >
            <option value="ALL">All Verdicts</option>
            <option value="REPAIR">REPAIR</option>
            <option value="REUSE">REUSE</option>
            <option value="RECYCLE">RECYCLE</option>
            <option value="CLARIFICATION_REQUIRED">CLARIFICATION</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="py-10 text-center text-xs text-sage">
          No assessments match your filter. Submit a device above to record a session.
        </div>
      ) : (
        <div className="mt-4 grid grid-cols-1 gap-3.5 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((item) => {
            const isSelected = item.analysis_id === activeId;
            const title =
              [item.brand, item.model].filter(Boolean).join(' ') || 'Unspecified Model';
            const Icon = item.device_category === 'laptop' ? Laptop : Smartphone;
            const shortVerdict =
              item.final_recommendation === 'CLARIFICATION_REQUIRED'
                ? 'CLARIFY'
                : item.final_recommendation;

            return (
              <div
                key={item.analysis_id}
                className={`flex min-w-0 flex-col justify-between overflow-hidden rounded-xl border p-4 transition ${
                  isSelected
                    ? 'border-emerald bg-emerald/10'
                    : 'border-white/10 bg-surface-elevated hover:border-emerald/40'
                }`}
              >
                <div className="min-w-0">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-2.5">
                      {item.image_preview_url ? (
                        <img
                          src={item.image_preview_url}
                          alt={title}
                          className="h-9 w-9 shrink-0 rounded-lg border border-white/15 object-cover"
                        />
                      ) : (
                        <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-white/10 bg-forest text-emerald">
                          <Icon className="h-4 w-4" />
                        </span>
                      )}
                      <div className="min-w-0">
                        <h4 className="truncate font-display text-sm font-bold text-ivory">{title}</h4>
                        <p className="truncate font-mono text-[10px] text-sage">
                          {item.analysis_id}
                        </p>
                      </div>
                    </div>
                    <span
                      title={item.final_recommendation}
                      className={`shrink-0 rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold ${
                        item.final_recommendation === 'CLARIFICATION_REQUIRED'
                          ? 'bg-copper text-charcoal'
                          : 'bg-emerald text-charcoal'
                      }`}
                    >
                      {shortVerdict}
                    </span>
                  </div>

                  <p className="mt-2.5 line-clamp-2 text-xs text-sage">
                    {item.symptom_description || 'No symptom description stored.'}
                  </p>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-3">
                  <span className="inline-flex items-center gap-1 font-mono text-[10px] text-softgray">
                    <Calendar className="h-3 w-3 shrink-0" />
                    {item.created_at.slice(0, 10)}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => onSelectAnalysis(item)}
                      className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-charcoal-green px-2.5 py-1 font-mono text-[10px] font-bold text-ivory hover:bg-forest cursor-pointer"
                    >
                      <Eye className="h-3 w-3" />
                      Inspect
                    </button>
                    <button
                      type="button"
                      onClick={() => onExportPdf(item)}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald px-2.5 py-1 font-mono text-[10px] font-bold text-charcoal hover:brightness-110 cursor-pointer"
                    >
                      <FileText className="h-3 w-3" />
                      PDF
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
