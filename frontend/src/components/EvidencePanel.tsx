import { AlertTriangle, CheckCircle2, ClipboardCheck, Shield } from 'lucide-react';
import type { AnalysisResponse } from '../types/repairloop';

interface EvidencePanelProps {
  analysis: AnalysisResponse;
}

export function EvidencePanel({ analysis }: EvidencePanelProps) {
  const diagFindings = analysis.agent_outputs.diagnosis?.findings || {};

  const directlyObserved =
    (analysis.confirmed_facts.visible_damage as string[] | undefined) ||
    (diagFindings.visible_damage as string[] | undefined) ||
    ['Symptom description provided by user; no photo fracture confirmed yet.'];

  const possibleUnconfirmed =
    (analysis.confirmed_facts.unconfirmed_internal_faults as string[] | undefined) ||
    (diagFindings.unconfirmed_internal_faults as string[] | undefined) ||
    (diagFindings.possible_faults as string[] | undefined) ||
    ['Hidden motherboard, connector, or internal electrical faults require physical inspection.'];

  const requiredChecks =
    (analysis.confirmed_facts.required_checks as string[] | undefined) ||
    (diagFindings.required_checks as string[] | undefined) ||
    ['Verify exact sub-model and perform bench inspection before ordering parts.'];

  const allEvidenceSources = Array.from(
    new Set(
      Object.values(analysis.agent_outputs).flatMap((agent) => agent?.evidence_sources || [])
    )
  );

  const allAssumptions = Array.from(
    new Set(
      Object.values(analysis.agent_outputs).flatMap((agent) => agent?.assumptions || [])
    )
  );

  return (
    <div className="rounded-2xl border border-white/12 bg-surface p-6 text-ivory shadow-sm">
      <div className="mb-5 flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-emerald">
            TRUST &amp; EVIDENCE SEPARATION
          </span>
          <h3 className="font-display text-lg font-bold text-ivory">
            Observed Facts vs. Unconfirmed Possibilities
          </h3>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-white/12 bg-charcoal-green px-3 py-1 font-mono text-[11px] text-sage">
          <Shield className="h-3.5 w-3.5 text-emerald" />
          Zero Hallucination Guard
        </span>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {/* Directly Observed */}
        <div className="rounded-xl border border-emerald/30 bg-emerald/10 p-4">
          <div className="flex items-center gap-2 font-display text-xs font-bold uppercase tracking-wider text-emerald">
            <CheckCircle2 className="h-4 w-4 text-emerald" />
            Directly Observed
          </div>
          <p className="mt-1 text-[11px] text-sage">
            Supported by the uploaded image or verified user input
          </p>
          <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-ivory/90">
            {directlyObserved.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>

        {/* Possible / Unconfirmed */}
        <div className="rounded-xl border border-copper/35 bg-copper/10 p-4">
          <div className="flex items-center gap-2 font-display text-xs font-bold uppercase tracking-wider text-copper">
            <AlertTriangle className="h-4 w-4 text-copper" />
            Possible / Unconfirmed
          </div>
          <p className="mt-1 text-[11px] text-sage">
            Hypotheses requiring physical bench diagnostics before repair
          </p>
          <ul className="mt-3 list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-ivory/90">
            {possibleUnconfirmed.map((item, idx) => (
              <li key={idx}>{item}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Required Physical Checks */}
      <div className="mt-5 rounded-xl border border-white/10 bg-charcoal-green p-4">
        <div className="flex items-center gap-2 font-mono text-[11px] font-bold uppercase tracking-wider text-ivory">
          <ClipboardCheck className="h-4 w-4 text-emerald" />
          Required Physical Checks Before Confirming Fault
        </div>
        <ol className="mt-2 list-decimal space-y-1 pl-5 text-xs text-sage">
          {requiredChecks.map((check, idx) => (
            <li key={idx}>{check}</li>
          ))}
        </ol>
      </div>

      {/* Sources & Assumptions */}
      <div className="mt-4 grid grid-cols-1 gap-4 border-t border-white/10 pt-4 text-xs md:grid-cols-2">
        <div>
          <p className="font-mono text-[10px] font-bold uppercase tracking-wider text-sage">
            Evidence Sources ({allEvidenceSources.length})
          </p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {allEvidenceSources.map((src, i) => (
              <span
                key={i}
                className="rounded-md border border-white/10 bg-surface-elevated px-2 py-0.5 font-mono text-[10px] text-sage"
              >
                {src}
              </span>
            ))}
          </div>
        </div>
        <div>
          <p className="font-mono text-[10px] font-bold uppercase tracking-wider text-sage">
            Model Assumptions ({allAssumptions.length})
          </p>
          <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[11px] text-sage">
            {allAssumptions.slice(0, 3).map((assump, i) => (
              <li key={i}>{assump}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
