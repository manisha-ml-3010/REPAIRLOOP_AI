import { motion } from 'motion/react';
import {
  Activity,
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Clock,
  Cpu,
  FileCheck2,
  Leaf,
  Loader2,
  ShieldCheck,
  UserCheck,
  Wrench,
} from 'lucide-react';
import type {
  AgentOutputContract,
  AnalysisResponse,
  ExecutionNodeState,
} from '../types/repairloop';

interface AgentPipelineGraphProps {
  analysis: AnalysisResponse | null;
  isRunning: boolean;
}

function mapContractState(
  contract: AgentOutputContract | undefined,
  isRunning: boolean,
  isEarlyNode = false
): ExecutionNodeState {
  if (isRunning) {
    return isEarlyNode ? 'Running' : 'Waiting';
  }
  if (!contract) return 'Waiting';
  if (contract.status === 'SUCCESS') return 'Completed';
  if (contract.status === 'CLARIFICATION_REQUIRED') return 'Requires clarification';
  if (contract.status === 'FAILED' || contract.status === 'INCOMPLETE') return 'Failed';
  return 'Waiting';
}

function stateStyles(state: ExecutionNodeState): {
  pill: string;
  border: string;
  icon: typeof CheckCircle2;
  spin?: boolean;
} {
  switch (state) {
    case 'Completed':
      return {
        pill: 'bg-emerald/20 text-emerald border-emerald/40',
        border: 'border-emerald/35',
        icon: CheckCircle2,
      };
    case 'Running':
      return {
        pill: 'bg-copper/20 text-copper border-copper/45',
        border: 'border-copper/45',
        icon: Loader2,
        spin: true,
      };
    case 'Requires clarification':
      return {
        pill: 'bg-amber-500/20 text-amber-300 border-amber-400/40',
        border: 'border-amber-400/40',
        icon: AlertCircle,
      };
    case 'Failed':
      return {
        pill: 'bg-red-500/20 text-red-300 border-red-400/40',
        border: 'border-red-400/40',
        icon: AlertCircle,
      };
    default:
      return {
        pill: 'bg-white/5 text-softgray border-white/12',
        border: 'border-white/12',
        icon: Clock,
      };
  }
}

export function AgentPipelineGraph({ analysis, isRunning }: AgentPipelineGraphProps) {
  const agents = analysis?.agent_outputs || {};

  const inputState: ExecutionNodeState = isRunning || analysis ? 'Completed' : 'Waiting';
  const orchState: ExecutionNodeState = isRunning
    ? 'Running'
    : analysis
      ? analysis.status === 'CLARIFICATION_REQUIRED'
        ? 'Requires clarification'
        : 'Completed'
      : 'Waiting';

  const diagState = mapContractState(agents.diagnosis, isRunning, true);
  const repState = mapContractState(agents.repairability, isRunning, false);
  const resState = mapContractState(agents.resource, isRunning, false);
  const sustState = mapContractState(agents.sustainability, isRunning, false);
  const decState = mapContractState(agents.decision, isRunning, false);

  const valState: ExecutionNodeState = isRunning
    ? 'Waiting'
    : !analysis
      ? 'Waiting'
      : analysis.status === 'CLARIFICATION_REQUIRED'
        ? 'Requires clarification'
        : 'Completed';

  const reportState: ExecutionNodeState = isRunning
    ? 'Waiting'
    : analysis
      ? analysis.status === 'CLARIFICATION_REQUIRED'
        ? 'Requires clarification'
        : 'Completed'
      : 'Waiting';

  const renderNode = (
    title: string,
    subtitle: string,
    state: ExecutionNodeState,
    Icon: typeof Cpu
  ) => {
    const style = stateStyles(state);
    const StateIcon = style.icon;
    return (
      <div
        className={`rounded-xl border ${style.border} bg-white/[0.03] p-3.5 transition-colors`}
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Icon className="h-4 w-4 text-sage" />
            <span className="font-display text-xs font-bold text-ivory">{title}</span>
          </div>
          <span
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold ${style.pill}`}
          >
            <StateIcon className={`h-3 w-3 ${style.spin ? 'animate-spin' : ''}`} />
            {state}
          </span>
        </div>
        <p className="mt-1.5 text-[11px] leading-snug text-softgray">{subtitle}</p>
      </div>
    );
  };

  return (
    <section
      id="technology"
      className="scroll-mt-24 border-y border-white/10 bg-charcoal px-4 py-16 text-ivory sm:px-8 lg:px-12"
    >
      <div id="how-it-works" className="scroll-mt-24 mx-auto max-w-7xl space-y-8">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-emerald">
              LANGGRAPH MULTI-AGENT ORCHESTRATION
            </p>
            <h2 className="mt-2 font-display text-2xl font-extrabold tracking-tight text-ivory sm:text-3xl">
              Real-Time Agent Execution Topology
            </h2>
            <p className="mt-1.5 max-w-2xl text-sm text-ivory/70">
              Sequential triage fans out into three parallel specialist evaluators before Decision
              synthesis, deterministic validation, and Hindsight memory retention.
            </p>
          </div>

          {analysis?.memory_context && (
            <div className="rounded-xl border border-emerald/30 bg-forest/40 px-4 py-2.5 text-xs">
              <div className="font-mono text-[10px] uppercase tracking-wider text-emerald">
                HINDSIGHT MEMORY · {analysis.memory_context.mode || 'ACTIVE'}
              </div>
              <div className="mt-0.5 font-semibold text-ivory">
                {analysis.memory_context.personalization_stage || 'Baseline Triage'}
              </div>
            </div>
          )}
        </div>

        {/* Connected Execution Flow */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-40px' }}
          transition={{ duration: 0.45 }}
          className="space-y-3"
        >
          {/* Tier 1: Input -> Orchestrator -> Diagnosis */}
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {renderNode('1. User Input', 'Photo, category, model & symptom text', inputState, UserCheck)}
            {renderNode('2. Master Orchestrator', 'LangGraph routing, retries & memory recall', orchState, Cpu)}
            {renderNode('3. Diagnosis Agent', 'Visible damage vs. unconfirmed fault triage', diagState, Activity)}
          </div>

          {/* Connector line */}
          <div className="flex items-center justify-center py-0.5" aria-hidden="true">
            <div className="h-4 w-px bg-gradient-to-b from-emerald/60 to-copper/60" />
          </div>

          {/* Tier 2: Parallel Specialists */}
          <div className="rounded-2xl border border-white/10 bg-white/[0.02] p-3">
            <div className="mb-2.5 flex items-center justify-between px-1">
              <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-copper">
                PARALLEL FAN-OUT SPECIALISTS
              </span>
              <span className="font-mono text-[10px] text-softgray">
                CONCURRENT EXECUTION
              </span>
            </div>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              {renderNode('4a. Repairability Agent', 'Feasibility, DIY skill & CSV cost range', repState, Wrench)}
              {renderNode('4b. Resource Agent', 'Matched parts, guides & R2v3/WEEE channels', resState, BookOpen)}
              {renderNode('4c. Sustainability Agent', 'Avoided kg CO₂e & material recovery LCA', sustState, Leaf)}
            </div>
          </div>

          {/* Connector line */}
          <div className="flex items-center justify-center py-0.5" aria-hidden="true">
            <div className="h-4 w-px bg-gradient-to-b from-copper/60 to-emerald/60" />
          </div>

          {/* Tier 3: Decision -> Validation -> Report */}
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {renderNode('5. Decision Agent', 'Synthesizes options + OmniRouter GPT OSS 120B', decState, Cpu)}
            {renderNode('6. Evidence Validation', 'Cross-agent safety & schema provenance check', valState, ShieldCheck)}
            {renderNode('7. Final Report', 'Decision dossier + 1-page PDF/QR export', reportState, FileCheck2)}
          </div>
        </motion.div>
      </div>
    </section>
  );
}
