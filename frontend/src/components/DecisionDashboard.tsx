import { useState } from 'react';
import { motion } from 'motion/react';
import {
  Activity,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Cpu,
  FileText,
  HelpCircle,
  Leaf,
  ShieldAlert,
  Sparkles,
  Wrench,
} from 'lucide-react';
import type { AgentOutputContract, AnalysisResponse } from '../types/repairloop';
import { CostCarbonChart } from './CostCarbonChart';
import { EvidencePanel } from './EvidencePanel';

interface DecisionDashboardProps {
  analysis: AnalysisResponse;
  onOpenClarification: () => void;
  onOpenIntakeSheet: () => void;
}

const AGENT_META = [
  { key: 'diagnosis', title: '1. Diagnosis', Icon: Activity },
  { key: 'repairability', title: '2. Repairability', Icon: Wrench },
  { key: 'resource', title: '3. Resource Availability', Icon: BookOpen },
  { key: 'sustainability', title: '4. Sustainability', Icon: Leaf },
  { key: 'decision', title: '5. Final Decision', Icon: Cpu },
] as const;

function summarizeFindings(key: string, contract?: AgentOutputContract): string[] {
  if (!contract) return ['Awaiting specialist execution.'];
  const f = contract.findings || {};
  if (key === 'diagnosis') {
    const vis = (f.visible_damage as string[] | undefined) || [];
    const faults = (f.possible_faults as string[] | undefined) || [];
    return [...vis.slice(0, 1), ...faults.slice(0, 2)];
  }
  if (key === 'repairability') {
    return [
      `Feasibility: ${String(f.feasibility || 'Pending')}`,
      `Complexity: ${String(f.complexity || 'Unknown')}`,
      `DIY Skill: ${String(f.diy_skill_level || 'Technician check')}`,
    ];
  }
  if (key === 'resource') {
    const guides = (f.repair_guides as unknown[] | undefined) || [];
    const parts = (f.compatible_parts as unknown[] | undefined) || [];
    return [
      `${guides.length} repair guide match(es)`,
      `${parts.length} candidate part record(s)`,
    ];
  }
  if (key === 'sustainability') {
    const est = (f.estimates as Record<string, unknown> | undefined) || {};
    const co2 = est.repair_co2e_avoided_kg ?? f.repair_co2e_avoided_kg;
    const mass = est.repair_mass_diverted_kg ?? f.device_mass_diverted_kg;
    return [
      co2 != null ? `Est. ${String(co2)} kg CO₂e avoided (Repair)` : 'Qualitative circular hierarchy',
      mass != null ? `Hardware mass: ${String(mass)} kg` : 'Mass benchmark pending model match',
    ];
  }
  if (key === 'decision') {
    return [
      `Action: ${String(f.recommended_action || 'Pending')}`,
      ...((f.next_steps as string[] | undefined) || []).slice(0, 2),
    ];
  }
  return ['Completed'];
}

export function DecisionDashboard({
  analysis,
  onOpenClarification,
  onOpenIntakeSheet,
}: DecisionDashboardProps) {
  const [expandedAgent, setExpandedAgent] = useState<string | null>(null);

  const decisionFindings = analysis.agent_outputs.decision?.findings || {};
  const rationale = String(
    decisionFindings.rationale ||
      'Additional model details are required before generating a grounded repair/reuse/recycle recommendation.'
  );
  const llmModel = decisionFindings.llm_model ? String(decisionFindings.llm_model) : null;
  const confidenceNote =
    analysis.agent_outputs.decision?.confidence_or_uncertainty ||
    analysis.agent_outputs.diagnosis?.confidence_or_uncertainty ||
    'Preliminary decision-support assessment.';

  const deviceTitle = [analysis.brand, analysis.model].filter(Boolean).join(' ') || 'Unspecified Model';

  const verdictBadgeColor =
    analysis.final_recommendation === 'REPAIR'
      ? 'bg-emerald text-charcoal'
      : analysis.final_recommendation === 'CLARIFICATION_REQUIRED'
        ? 'bg-copper text-charcoal'
        : 'bg-ivory text-charcoal';

  return (
    <div id="dashboard" className="scroll-mt-28 space-y-6">
      {/* Safety & Hazard Alert Banner */}
      {analysis.warnings.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl border border-red-400/45 bg-red-950/55 p-5 text-red-100 shadow-sm"
        >
          <div className="flex items-center gap-2 font-display text-sm font-bold text-red-300">
            <ShieldAlert className="h-5 w-5 text-red-400" />
            Important Safety &amp; Uncertainty Warnings
          </div>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-relaxed text-red-100/90">
            {analysis.warnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </motion.div>
      )}

      {/* Primary Recommendation Card */}
      <div className="rounded-2xl border border-emerald/35 bg-gradient-to-br from-surface-elevated to-forest p-6 text-ivory shadow-[0_0_40px_rgba(21,150,111,0.12)]">
        <div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span
                className={`rounded-full px-3.5 py-1 font-mono text-xs font-extrabold tracking-wide ${verdictBadgeColor}`}
              >
                VERDICT: {analysis.final_recommendation}
              </span>
              <span className="font-mono text-xs text-sage">
                {deviceTitle} ({analysis.device_category})
              </span>
              {analysis.latency_ms != null && (
                <span className="rounded-md border border-white/15 bg-charcoal/50 px-2 py-0.5 font-mono text-[10px] text-sage">
                  {analysis.latency_ms} ms · {analysis.source_mode || 'live'}
                </span>
              )}
            </div>

            {Boolean(decisionFindings.recommended_action) && (
              <p className="font-mono text-xs font-semibold text-copper">
                Recommended Action: {String(decisionFindings.recommended_action)}
              </p>
            )}

            <p className="max-w-3xl text-sm leading-relaxed text-ivory/90">{rationale}</p>

            <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-sage">
              <span>
                <strong className="text-ivory">Confidence:</strong> {confidenceNote}
              </span>
              {llmModel && (
                <span className="inline-flex items-center gap-1 rounded-md border border-emerald/40 bg-emerald/15 px-2 py-0.5 font-mono text-[10px] text-emerald">
                  <Sparkles className="h-3 w-3" />
                  {llmModel}
                </span>
              )}
            </div>
          </div>

          <div className="flex shrink-0 flex-wrap gap-2.5">
            {analysis.final_recommendation === 'CLARIFICATION_REQUIRED' && (
              <button
                type="button"
                onClick={onOpenClarification}
                className="inline-flex items-center gap-1.5 rounded-xl bg-copper px-4 py-2.5 font-display text-xs font-bold text-charcoal shadow-sm transition hover:brightness-110 cursor-pointer"
              >
                <HelpCircle className="h-4 w-4" />
                Clarify Device Model
              </button>
            )}
            <button
              type="button"
              onClick={onOpenIntakeSheet}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald px-4 py-2.5 font-display text-xs font-bold text-charcoal shadow-sm transition hover:brightness-110 cursor-pointer"
            >
              <FileText className="h-4 w-4" />
              Technician Intake PDF &amp; QR
            </button>
          </div>
        </div>

        {/* Hindsight Memory Learning Strip */}
        {analysis.memory_context && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-white/12 pt-3 text-xs text-sage">
            <span>
              <strong className="text-ivory">Hindsight Memory:</strong>{' '}
              {analysis.memory_context.personalization_stage || 'Baseline'} —{' '}
              {analysis.memory_context.summary}
            </span>
            <span className="font-mono text-[10px] uppercase text-emerald">
              USER: {analysis.memory_context.user_id || 'guest'}
            </span>
          </div>
        )}
      </div>

      {/* 5 Individual Specialist Diagnostic Cards */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-display text-base font-bold text-ivory">
            Specialist Agent Breakdown
          </h3>
          <span className="font-mono text-[11px] text-sage">
            Click any card to inspect assumptions &amp; evidence
          </span>
        </div>

        <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          {AGENT_META.map(({ key, title, Icon }) => {
            const contract = analysis.agent_outputs[key];
            const isExpanded = expandedAgent === key;
            const summaryLines = summarizeFindings(key, contract);
            const status = contract?.status || 'PENDING';
            const shortStatus =
              status === 'SUCCESS'
                ? 'OK'
                : status === 'CLARIFICATION_REQUIRED'
                  ? 'CLARIFY'
                  : status;

            return (
              <div
                key={key}
                className="flex min-w-0 flex-col justify-between overflow-hidden rounded-2xl border border-white/12 bg-surface p-4 shadow-sm transition hover:border-emerald/45 hover:bg-surface-elevated"
              >
                <div className="min-w-0">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-1.5">
                      <Icon className="h-4 w-4 shrink-0 text-emerald" />
                      <h4 className="font-display text-xs font-bold leading-snug text-ivory">
                        {title}
                      </h4>
                    </div>
                    <span
                      title={status}
                      className={`shrink-0 rounded-full border px-2 py-0.5 font-mono text-[9px] font-bold ${
                        status === 'SUCCESS'
                          ? 'border-emerald/35 bg-emerald/15 text-emerald'
                          : status === 'CLARIFICATION_REQUIRED'
                            ? 'border-copper/40 bg-copper/20 text-copper'
                            : 'border-white/12 bg-white/5 text-softgray'
                      }`}
                    >
                      {shortStatus}
                    </span>
                  </div>

                  <ul className="mt-3 space-y-1 text-xs text-ivory/85">
                    {summaryLines.map((line, i) => (
                      <li key={i} className="line-clamp-2 leading-snug">
                        • {line}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-3 border-t border-white/10 pt-2.5">
                  <p className="line-clamp-2 text-[11px] text-sage">
                    {contract?.confidence_or_uncertainty || 'Pending execution'}
                  </p>
                  <button
                    type="button"
                    onClick={() => setExpandedAgent(isExpanded ? null : key)}
                    className="mt-2 inline-flex items-center gap-1 font-mono text-[10px] font-semibold text-emerald hover:underline cursor-pointer"
                  >
                    {isExpanded ? 'Hide Details' : 'Expand Details'}
                    {isExpanded ? (
                      <ChevronUp className="h-3 w-3" />
                    ) : (
                      <ChevronDown className="h-3 w-3" />
                    )}
                  </button>

                  {isExpanded && contract && (
                    <div className="mt-2 space-y-1.5 rounded-xl border border-white/10 bg-charcoal-green p-2.5 text-[11px] text-sage">
                      <div>
                        <strong className="font-mono text-[10px] uppercase text-ivory">Evidence:</strong>{' '}
                        {contract.evidence_sources.join(', ') || 'None'}
                      </div>
                      <div>
                        <strong className="font-mono text-[10px] uppercase text-ivory">Assumptions:</strong>{' '}
                        {contract.assumptions.join(' ') || 'None'}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Evidence Interface + Cost vs Carbon Visualization */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <EvidencePanel analysis={analysis} />
        <CostCarbonChart analysis={analysis} />
      </div>
    </div>
  );
}
