import { useState } from 'react';
import { motion } from 'motion/react';
import { Info, Leaf, Recycle, Wrench } from 'lucide-react';
import type { AnalysisResponse } from '../types/repairloop';

interface CostCarbonChartProps {
  analysis: AnalysisResponse;
}

export function CostCarbonChart({ analysis }: CostCarbonChartProps) {
  const [perspective, setPerspective] = useState<'carbon' | 'mass'>('carbon');

  const cost = analysis.cost_metrics;
  const sust = analysis.sustainability_metrics;

  const repairCostLabel =
    cost?.repairMinUsd != null && cost?.repairMaxUsd != null
      ? `$${Math.round(cost.repairMinUsd)}–$${Math.round(cost.repairMaxUsd)} ${cost.currency}`
      : 'Omitted (Unknown Part)';

  const repairMidCost =
    cost?.repairMinUsd != null && cost?.repairMaxUsd != null
      ? Math.round((cost.repairMinUsd + cost.repairMaxUsd) / 2)
      : 0;

  const scenarios = [
    {
      name: 'Repair',
      subtitle: cost?.complexity || 'Moderate',
      costLabel: repairCostLabel,
      costUsd: repairMidCost,
      co2Saved: sust?.repairCo2SavedKg ?? 0,
      massKg: sust?.deviceMassKg ?? 0,
      note: `DIY Skill: ${cost?.diySkillLevel || 'Technician / Intermediate'}`,
      accentClass: 'bg-emerald',
      Icon: Wrench,
    },
    {
      name: 'Reuse',
      subtitle: 'Secondary Role',
      costLabel: `$${cost?.reuseMinUsd ?? 0}–$${cost?.reuseMaxUsd ?? 25} USD`,
      costUsd: cost?.reuseMaxUsd ?? 25,
      co2Saved: sust?.reuseCo2SavedKg ?? 0,
      massKg: sust?.deviceMassKg ?? 0,
      note: 'Retains functional core without new primary parts',
      accentClass: 'bg-teal-muted',
      Icon: Leaf,
    },
    {
      name: 'Recycle',
      subtitle: 'Certified Drop-Off',
      costLabel: '$0 (Drop-Off)',
      costUsd: cost?.recycleCostUsd ?? 0,
      co2Saved: sust?.recycleCo2SavedKg ?? 0,
      massKg: sust?.recycleMassRecoveredKg ?? 0,
      note: sust?.materialRecoverySummary || 'R2v3 / WEEE material recovery',
      accentClass: 'bg-copper',
      Icon: Recycle,
    },
  ];

  const maxCo2 = Math.max(10, ...scenarios.map((s) => s.co2Saved));
  const maxMass = Math.max(0.2, ...scenarios.map((s) => s.massKg));
  const maxCost = Math.max(100, ...scenarios.map((s) => s.costUsd));

  return (
    <div
      id="sustainability"
      className="scroll-mt-28 rounded-2xl border border-white/12 bg-surface p-6 text-ivory shadow-sm"
    >
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3 border-b border-white/10 pb-4">
        <div>
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-emerald">
            COST VS. ENVIRONMENTAL IMPACT
          </span>
          <h3 className="font-display text-lg font-bold text-ivory">
            Repair vs. Reuse vs. Recycle Trade-Offs
          </h3>
          <p className="mt-0.5 text-xs text-sage">
            Estimated values are explicitly labeled and never presented as ISO-verified audits.
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-white/12 bg-charcoal-green p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setPerspective('carbon')}
            className={`rounded-lg px-3 py-1.5 transition cursor-pointer ${
              perspective === 'carbon'
                ? 'bg-emerald text-charcoal'
                : 'text-sage hover:text-ivory'
            }`}
          >
            Cost vs. CO₂e
          </button>
          <button
            type="button"
            onClick={() => setPerspective('mass')}
            className={`rounded-lg px-3 py-1.5 transition cursor-pointer ${
              perspective === 'mass'
                ? 'bg-emerald text-charcoal'
                : 'text-sage hover:text-ivory'
            }`}
          >
            Mass Recovery (kg)
          </button>
        </div>
      </div>

      {/* 3 Comparison Cards + Animated Bars */}
      <div className="space-y-4">
        {scenarios.map(({ name, subtitle, costLabel, costUsd, co2Saved, massKg, note, accentClass, Icon }) => {
          const primaryValue = perspective === 'carbon' ? co2Saved : massKg;
          const primaryMax = perspective === 'carbon' ? maxCo2 : maxMass;
          const primaryPct = Math.round((primaryValue / primaryMax) * 100);
          const costPct = Math.round((costUsd / maxCost) * 100);

          return (
            <div
              key={name}
              className="rounded-xl border border-white/10 bg-surface-elevated p-4 transition hover:border-emerald/40"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-white/10 bg-forest text-emerald">
                    <Icon className="h-4 w-4" />
                  </span>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-display text-sm font-bold text-ivory">{name}</span>
                      <span className="rounded-md border border-white/10 bg-charcoal-green px-2 py-0.5 font-mono text-[10px] text-sage">
                        {subtitle}
                      </span>
                    </div>
                    <p className="text-[11px] text-sage">{note}</p>
                  </div>
                </div>

                <div className="text-right font-mono text-xs">
                  <div className="font-bold text-ivory">
                    {perspective === 'carbon'
                      ? `${co2Saved.toFixed(1)} kg CO₂e avoided (est.)`
                      : `${massKg.toFixed(2)} kg diverted/recovered (est.)`}
                  </div>
                  <div className="text-[11px] text-copper">Cost: {costLabel}</div>
                </div>
              </div>

              <div className="mt-3 space-y-2">
                <div className="flex items-center gap-3">
                  <span className="w-24 font-mono text-[10px] uppercase text-sage">
                    {perspective === 'carbon' ? 'CO₂e Avoided' : 'Mass (kg)'}
                  </span>
                  <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-white/10">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${Math.max(4, primaryPct)}%` }}
                      transition={{ type: 'spring', stiffness: 260, damping: 28 }}
                      className={`h-full rounded-full ${accentClass}`}
                    />
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <span className="w-24 font-mono text-[10px] uppercase text-sage">
                    Est. Outlay
                  </span>
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/10">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${costUsd > 0 ? Math.max(4, costPct) : 2}%` }}
                      transition={{ type: 'spring', stiffness: 260, damping: 28 }}
                      className="h-full rounded-full bg-copper"
                    />
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Explicit Provenance & Assumptions */}
      <div className="mt-4 rounded-xl border border-white/10 bg-charcoal-green p-3.5 text-[11px] leading-relaxed text-sage">
        <div className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase text-ivory">
          <Info className="h-3.5 w-3.5 text-emerald" />
          Methodology &amp; Provenance (Labeled Estimates)
        </div>
        <p className="mt-1 break-words">
          Cost source: <span className="font-mono break-all">{cost?.source || 'sample_demo'}</span> · LCA
          source: <span className="font-mono break-all">{sust?.source || 'sample_demo'}</span>
        </p>
        {sust?.assumptions?.slice(0, 2).map((a, idx) => (
          <p key={idx} className="mt-0.5 text-sage/85">
            • {a}
          </p>
        ))}
      </div>
    </div>
  );
}
