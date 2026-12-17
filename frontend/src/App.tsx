import { Component, useEffect, useRef, useState, type ReactNode } from 'react';
import type Lenis from 'lenis';
import { AgentPipelineGraph } from './components/AgentPipelineGraph';
import { DiagnosticWorkspace } from './components/DiagnosticWorkspace';
import { HeroFrameSequence } from './components/HeroFrameSequence';
import { Navbar } from './components/Navbar';
import { DEMO_PRESETS } from './data/demoScenarios';
import {
  loadSavedHistory,
  repairLoopApi,
  saveAssessmentToHistory,
} from './services/api';
import type { AnalysisRequestPayload, AnalysisResponse } from './types/repairloop';

class RootErrorBoundary extends Component<
  { children: ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: { children: ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-charcoal p-6 text-ivory">
          <div className="max-w-md rounded-2xl border border-white/15 bg-forest/30 p-6">
            <h1 className="font-display text-lg font-bold">Interface Recovery</h1>
            <p className="mt-2 text-xs text-sage">{this.state.message}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-4 rounded-xl bg-emerald px-4 py-2 text-xs font-bold text-charcoal"
            >
              Reload Application
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

export function App() {
  const lenisRef = useRef<Lenis | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [isRunning, setIsRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [history, setHistory] = useState<AnalysisResponse[]>(() => {
    const saved = loadSavedHistory();
    return saved.length > 0 ? saved : [DEMO_PRESETS[0].response];
  });

  const [activeAnalysis, setActiveAnalysis] = useState<AnalysisResponse>(
    () => loadSavedHistory()[0] || DEMO_PRESETS[0].response
  );

  useEffect(() => {
    repairLoopApi.healthCheck().then((res) => setBackendOnline(res.ok));
  }, []);

  const navigateToSection = (sectionId: string) => {
    const el = document.getElementById(sectionId);
    if (!el) return;
    const offset = sectionId === 'hero' ? 0 : -104;
    if (lenisRef.current) {
      lenisRef.current.scrollTo(el, { offset });
    } else {
      el.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const handleSubmitAssessment = async (
    payload: AnalysisRequestPayload,
    options: { instantDemo: boolean; presetId?: string }
  ): Promise<AnalysisResponse | null> => {
    setIsRunning(true);
    setErrorMsg(null);
    try {
      const result = await repairLoopApi.analyzeDevice(payload, options);
      setActiveAnalysis(result);
      setHistory(saveAssessmentToHistory(result));
      return result;
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Assessment request failed.');
      return null;
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <RootErrorBoundary>
      <div className="min-h-screen bg-charcoal text-ivory">
        <Navbar onNavigateSection={navigateToSection} backendOnline={backendOnline} />

        <main>
          <HeroFrameSequence
            lenisRef={lenisRef}
            onAnalyzeDevice={() => navigateToSection('workspace')}
            onExploreTechnology={() => navigateToSection('technology')}
          />

          <AgentPipelineGraph analysis={activeAnalysis} isRunning={isRunning} />

          <DiagnosticWorkspace
            activeAnalysis={activeAnalysis}
            history={history}
            backendOnline={backendOnline}
            isRunning={isRunning}
            errorMsg={errorMsg}
            onSubmitAssessment={handleSubmitAssessment}
            onSelectAnalysis={(item) => setActiveAnalysis(item)}
          />
        </main>

        <footer className="border-t border-white/10 bg-charcoal px-6 py-8 text-center text-xs text-sage">
          <p className="font-display font-semibold text-ivory">
            RepairLoop AI · Cinematic Circular Intelligence
          </p>
          <p className="mt-1 text-sage/85">
            Decision-support platform for smartphones and laptops. Not a certified repair diagnosis
            system; costs, part statuses, and CO₂e reductions are labeled estimates unless backed by
            verified current data.
          </p>
        </footer>
      </div>
    </RootErrorBoundary>
  );
}

export default App;
