import { AnimatePresence, motion } from 'motion/react';
import { Download, Printer, QrCode, ShieldAlert, X } from 'lucide-react';
import { repairLoopApi } from '../services/api';
import type { AnalysisResponse } from '../types/repairloop';

interface IntakeSheetModalProps {
  open: boolean;
  analysis: AnalysisResponse | null;
  onClose: () => void;
}

export function IntakeSheetModal({ open, analysis, onClose }: IntakeSheetModalProps) {
  if (!analysis) return null;

  const diagFindings = analysis.agent_outputs.diagnosis?.findings || {};
  const visibleDamage =
    (analysis.confirmed_facts.visible_damage as string[] | undefined) ??
    (diagFindings.visible_damage as string[] | undefined) ??
    [];
  const possibleFaults =
    (analysis.confirmed_facts.unconfirmed_internal_faults as string[] | undefined) ??
    (diagFindings.possible_faults as string[] | undefined) ??
    [];
  const requiredChecks =
    (analysis.confirmed_facts.required_checks as string[] | undefined) ??
    (diagFindings.required_checks as string[] | undefined) ??
    [];
  const nextSteps =
    (analysis.agent_outputs.decision?.findings?.next_steps as string[] | undefined) ?? [];

  const cost = analysis.cost_metrics;
  const sust = analysis.sustainability_metrics;
  const costText =
    cost?.repairMinUsd != null && cost?.repairMaxUsd != null
      ? `$${Math.round(cost.repairMinUsd)}–$${Math.round(cost.repairMaxUsd)} ${cost.currency} (estimate)`
      : 'Pending physical inspection';

  return (
    <AnimatePresence>
      {open && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="intake-sheet-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/85 p-4 backdrop-blur-sm"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 8 }}
            transition={{ type: 'spring', stiffness: 300, damping: 28 }}
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-emerald/30 bg-surface p-6 text-ivory shadow-2xl print:bg-white print:text-black"
          >
            <div className="flex items-start justify-between border-b border-white/12 pb-4">
              <div className="flex items-center gap-3">
                <img
                  src="/logo.jpg"
                  alt="RepairLoop AI logo"
                  className="h-11 w-11 shrink-0 rounded-xl border border-emerald/35 object-cover"
                />
                <div>
                  <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-emerald">
                    REPAIRLOOP AI · 1-PAGE TECHNICIAN INTAKE SHEET
                  </p>
                  <h2 id="intake-sheet-title" className="font-display text-xl font-extrabold text-ivory">
                    {analysis.brand || 'Unknown Brand'} {analysis.model || 'Unknown Model'} (
                    {analysis.device_category})
                  </h2>
                  <p className="font-mono text-xs text-sage">
                    ID: {analysis.analysis_id} · Verdict: {analysis.final_recommendation} · Status:{' '}
                    {analysis.status}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                aria-label="Close intake sheet"
                className="no-print rounded-lg p-1.5 text-sage hover:bg-surface-elevated hover:text-ivory cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Symptoms */}
            <div className="mt-4 rounded-xl border border-white/10 bg-charcoal-green p-3.5 text-xs">
              <strong className="font-mono text-[10px] uppercase text-sage">
                User-Reported Symptoms:
              </strong>
              <p className="mt-1 text-ivory">
                {analysis.symptom_description || 'No symptom description provided.'}
              </p>
            </div>

            {analysis.warnings.length > 0 && (
              <div className="mt-4 rounded-xl border border-red-400/45 bg-red-950/60 p-3.5 text-xs text-red-100">
                <div className="flex items-center gap-1.5 font-bold text-red-300">
                  <ShieldAlert className="h-4 w-4 text-red-400" />
                  Safety &amp; Hazard Flags
                </div>
                <ul className="mt-1 list-disc pl-4">
                  {analysis.warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-white/10 bg-surface-elevated p-3.5">
                <h3 className="font-display text-xs font-bold uppercase tracking-wider text-emerald">
                  Visible Observations
                </h3>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-ivory/90">
                  {(visibleDamage.length ? visibleDamage : ['Text-only triage; no photo fractures logged.']).map(
                    (item, i) => (
                      <li key={i}>{item}</li>
                    )
                  )}
                </ul>
              </div>

              <div className="rounded-xl border border-white/10 bg-surface-elevated p-3.5">
                <h3 className="font-display text-xs font-bold uppercase tracking-wider text-copper">
                  Possible Faults &amp; Bench Checks
                </h3>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-ivory/90">
                  {possibleFaults.slice(0, 2).map((item, i) => (
                    <li key={`pf-${i}`}>{item}</li>
                  ))}
                  {requiredChecks.slice(0, 2).map((item, i) => (
                    <li key={`rc-${i}`}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Cost & Sustainability Estimate Summary */}
            <div className="mt-4 grid grid-cols-1 gap-3 rounded-xl border border-white/10 bg-charcoal-green p-3.5 text-xs sm:grid-cols-2">
              <div>
                <span className="font-mono text-[10px] uppercase text-sage">
                  Repairability &amp; Cost (Est.)
                </span>
                <p className="mt-0.5 font-bold text-ivory">{costText}</p>
                <p className="text-[11px] text-sage">
                  Skill: {cost?.diySkillLevel || 'Technician'} · {cost?.feasibility || 'Pending'}
                </p>
              </div>
              <div>
                <span className="font-mono text-[10px] uppercase text-sage">
                  Circular Impact (Est.)
                </span>
                <p className="mt-0.5 font-bold text-ivory">
                  {sust?.repairCo2SavedKg != null
                    ? `~${sust.repairCo2SavedKg} kg CO₂e avoided`
                    : 'Estimate pending model'}
                </p>
                <p className="text-[11px] text-sage">
                  {sust?.materialRecoverySummary || 'Certified R2v3/WEEE recovery'}
                </p>
              </div>
            </div>

            {nextSteps.length > 0 && (
              <div className="mt-4 rounded-xl border border-white/10 bg-surface-elevated p-3.5">
                <h3 className="font-display text-xs font-bold uppercase tracking-wider text-ivory">
                  Recommended Next Steps
                </h3>
                <ol className="mt-2 list-decimal space-y-1 pl-4 text-xs text-sage">
                  {nextSteps.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              </div>
            )}

            <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-white/12 pt-4">
              <p className="max-w-sm text-[11px] text-sage">
                Decision-support brief only. All costs and CO₂e impacts are labeled estimates.
              </p>
              <div className="no-print flex flex-wrap items-center gap-2">
                {analysis.source_mode === 'live-api' && (
                  <>
                    <a
                      href={repairLoopApi.getQrExportUrl(analysis.analysis_id)}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-xs font-semibold text-ivory hover:bg-forest"
                    >
                      <QrCode className="h-3.5 w-3.5 text-emerald" />
                      Backend QR
                    </a>
                    <a
                      href={repairLoopApi.getPdfExportUrl(analysis.analysis_id)}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-xs font-semibold text-ivory hover:bg-forest"
                    >
                      <Download className="h-3.5 w-3.5 text-emerald" />
                      Backend PDF
                    </a>
                  </>
                )}
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-emerald px-4 py-2 text-xs font-bold text-charcoal hover:brightness-110 cursor-pointer"
                >
                  <Printer className="h-3.5 w-3.5" />
                  Print / Save PDF
                </button>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
