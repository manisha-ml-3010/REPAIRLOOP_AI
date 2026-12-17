import { useState } from 'react';
import { BookOpen, History, LayoutDashboard } from 'lucide-react';
import { repairLoopApi } from '../services/api';
import type { AnalysisRequestPayload, AnalysisResponse } from '../types/repairloop';
import { DecisionDashboard } from './DecisionDashboard';
import { DeviceIntakePanel } from './DeviceIntakePanel';
import { HistorySection } from './HistorySection';
import { IntakeSheetModal } from './IntakeSheetModal';
import { KnowledgeExplorer } from './KnowledgeExplorer';
import { UncertaintyDialog } from './UncertaintyDialog';

interface DiagnosticWorkspaceProps {
  activeAnalysis: AnalysisResponse;
  history: AnalysisResponse[];
  backendOnline: boolean;
  isRunning: boolean;
  errorMsg: string | null;
  onSubmitAssessment: (
    payload: AnalysisRequestPayload,
    options: { instantDemo: boolean; presetId?: string }
  ) => Promise<AnalysisResponse | null>;
  onSelectAnalysis: (analysis: AnalysisResponse) => void;
}

type WorkspaceTab = 'dashboard' | 'knowledge' | 'history';

export function DiagnosticWorkspace({
  activeAnalysis,
  history,
  backendOnline,
  isRunning,
  errorMsg,
  onSubmitAssessment,
  onSelectAnalysis,
}: DiagnosticWorkspaceProps) {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>('dashboard');
  const [showUncertainty, setShowUncertainty] = useState(false);
  const [showIntakeSheet, setShowIntakeSheet] = useState(false);
  const [lastPayload, setLastPayload] = useState<AnalysisRequestPayload | null>(null);

  const handleSubmitWrapper = async (
    payload: AnalysisRequestPayload,
    options: { instantDemo: boolean; presetId?: string }
  ) => {
    setLastPayload(payload);
    setActiveTab('dashboard');
    const res = await onSubmitAssessment(payload, options);
    if (res?.final_recommendation === 'CLARIFICATION_REQUIRED') {
      setShowUncertainty(true);
    }
  };

  const handleClarificationSubmit = async (brand: string, model: string) => {
    setShowUncertainty(false);
    const base: AnalysisRequestPayload = lastPayload ?? {
      device_category: activeAnalysis.device_category,
      symptom_description:
        activeAnalysis.symptom_description || 'Screen or power issue reported.',
      user_id: activeAnalysis.memory_context?.user_id || 'kushal-repeat-maker',
    };
    await handleSubmitWrapper(
      { ...base, brand, model },
      { instantDemo: !backendOnline }
    );
  };

  const handleExportPdfFromHistory = (item: AnalysisResponse) => {
    if (item.source_mode === 'live-api') {
      window.open(repairLoopApi.getPdfExportUrl(item.analysis_id), '_blank', 'noreferrer');
    } else {
      onSelectAnalysis(item);
      setShowIntakeSheet(true);
    }
  };

  return (
    <section
      id="workspace"
      className="scroll-mt-24 bg-gradient-to-b from-charcoal via-charcoal-green to-charcoal px-4 py-16 text-ivory sm:px-8 lg:px-12"
    >
      <div id="platform" className="scroll-mt-28 mx-auto max-w-7xl space-y-8">
        {/* Workspace Section Header & Tab Bar */}
        <div className="flex flex-col justify-between gap-4 border-b border-white/12 pb-6 md:flex-row md:items-end">
          <div>
            <span className="font-mono text-[11px] uppercase tracking-[0.16em] text-emerald">
              ANALYTICAL DECISION WORKSPACE
            </span>
            <h2 className="mt-1.5 font-display text-3xl font-extrabold tracking-tight text-ivory">
              RepairLoop Intelligence Suite
            </h2>
            <p className="mt-1 max-w-2xl text-sm text-sage">
              Upload device evidence, inspect multi-agent findings, explore verified knowledge
              records, or review saved assessment dossiers.
            </p>
          </div>

          <div
            role="tablist"
            aria-label="Workspace Views"
            className="inline-flex flex-wrap gap-1.5 rounded-2xl border border-white/12 bg-surface p-1.5"
          >
            {(
              [
                { id: 'dashboard', label: 'Decision Dashboard', Icon: LayoutDashboard },
                { id: 'knowledge', label: 'Knowledge Base', Icon: BookOpen },
                { id: 'history', label: `History (${history.length})`, Icon: History },
              ] as const
            ).map(({ id, label, Icon }) => (
              <button
                key={id}
                role="tab"
                type="button"
                aria-selected={activeTab === id}
                onClick={() => setActiveTab(id)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 font-display text-xs font-bold transition cursor-pointer ${
                  activeTab === id
                    ? 'bg-emerald text-charcoal shadow-sm'
                    : 'text-sage hover:bg-surface-elevated hover:text-ivory'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Main 2-Column Application Grid */}
        <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
          {/* Compact Left Intake Sidebar */}
          <aside className="lg:col-span-4">
            <DeviceIntakePanel
              onSubmitAssessment={handleSubmitWrapper}
              backendOnline={backendOnline}
              isRunning={isRunning}
              errorMsg={errorMsg}
              syncedBrand={activeAnalysis.brand}
              syncedModel={activeAnalysis.model}
            />
          </aside>

          {/* Primary Right View */}
          <div className="lg:col-span-8">
            {activeTab === 'dashboard' && (
              <DecisionDashboard
                analysis={activeAnalysis}
                onOpenClarification={() => setShowUncertainty(true)}
                onOpenIntakeSheet={() => setShowIntakeSheet(true)}
              />
            )}

            {activeTab === 'knowledge' && (
              <KnowledgeExplorer
                defaultQuery={activeAnalysis.model || ''}
                backendOnline={backendOnline}
              />
            )}

            {activeTab === 'history' && (
              <HistorySection
                history={history}
                activeId={activeAnalysis.analysis_id}
                onSelectAnalysis={(item) => {
                  onSelectAnalysis(item);
                  setActiveTab('dashboard');
                }}
                onExportPdf={handleExportPdfFromHistory}
              />
            )}
          </div>
        </div>
      </div>

      <UncertaintyDialog
        open={showUncertainty}
        analysis={activeAnalysis}
        onClose={() => setShowUncertainty(false)}
        onSubmitClarification={handleClarificationSubmit}
      />

      <IntakeSheetModal
        open={showIntakeSheet}
        analysis={activeAnalysis}
        onClose={() => setShowIntakeSheet(false)}
      />
    </section>
  );
}
