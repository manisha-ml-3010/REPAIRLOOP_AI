import {
  DEMO_PRESETS,
  VERIFIED_GUIDES,
  VERIFIED_PARTS,
  VERIFIED_SERVICE_RESOURCES,
} from '../data/demoScenarios';
import type {
  AgentOutputContract,
  AnalysisRequestPayload,
  AnalysisResponse,
  GuideRecord,
  MemoryContext,
  NormalizedCostMetrics,
  NormalizedSustainabilityMetrics,
  PartRecord,
  ServiceResourceRecord,
} from '../types/repairloop';

export class ApiError extends Error {
  statusCode: number;
  details?: unknown;

  constructor(message: string, statusCode = 500, details?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.statusCode = statusCode;
    this.details = details;
  }
}

const HISTORY_STORAGE_KEY = 'repairloop_assessment_history_v1';

async function parseJsonSafe<T>(res: Response): Promise<T> {
  const text = await res.text();
  try {
    return JSON.parse(text) as T;
  } catch {
    throw new ApiError(`Invalid JSON response (${res.status})`, res.status, text);
  }
}

function extractNumeric(val: unknown): number | null {
  if (typeof val === 'number' && Number.isFinite(val)) return val;
  if (val && typeof val === 'object' && 'value' in val) {
    const inner = (val as { value?: unknown }).value;
    if (typeof inner === 'number' && Number.isFinite(inner)) return inner;
  }
  return null;
}

/** Normalize raw FastAPI AnalysisResponse into strong frontend dashboard metrics without altering backend contracts. */
export function normalizeBackendAnalysis(
  raw: Record<string, unknown>,
  requestPayload?: AnalysisRequestPayload,
  latencyMs = 0,
  sourceMode: 'live-api' | 'instant-demo' = 'live-api'
): AnalysisResponse {
  const agents = (raw.agent_outputs || {}) as Record<string, AgentOutputContract>;
  const repFindings = (agents.repairability?.findings || {}) as Record<string, unknown>;
  const sustFindings = (agents.sustainability?.findings || {}) as Record<string, unknown>;
  const modelEstimates = (raw.model_estimates || {}) as Record<string, unknown>;

  const estCostRaw = (repFindings.estimated_cost_range || {}) as Record<string, unknown>;
  const minCost =
    extractNumeric(estCostRaw.min_cost) ?? extractNumeric(estCostRaw.min) ?? null;
  const maxCost =
    extractNumeric(estCostRaw.max_cost) ?? extractNumeric(estCostRaw.max) ?? null;

  const costMetrics: NormalizedCostMetrics = {
    repairMinUsd: minCost,
    repairMaxUsd: maxCost,
    reuseMinUsd: 0,
    reuseMaxUsd: 25,
    recycleCostUsd: 0,
    currency: String(estCostRaw.currency || 'USD'),
    complexity: String(repFindings.complexity || 'Moderate'),
    diySkillLevel: String(repFindings.diy_skill_level || 'Technician / Intermediate'),
    feasibility: String(repFindings.feasibility || 'Pending Assessment'),
    isEstimated: true,
    source: String(estCostRaw.source || 'services/cost_service.py + knowledge_base/parts.csv'),
    dateChecked: String(estCostRaw.date_checked || '2026-12-10'),
  };

  const sustEst = (sustFindings.estimates || {}) as Record<string, unknown>;
  const matPotential = (sustFindings.material_recovery_potential || {}) as Record<string, unknown>;

  const sustainabilityMetrics: NormalizedSustainabilityMetrics = {
    repairCo2SavedKg:
      extractNumeric(sustEst.repair_co2e_avoided_kg) ??
      extractNumeric(sustFindings.repair_co2e_saved_kg),
    reuseCo2SavedKg: extractNumeric(sustEst.reuse_co2e_avoided_kg),
    recycleCo2SavedKg: extractNumeric(sustEst.recycle_co2e_avoided_kg),
    deviceMassKg:
      extractNumeric(sustEst.repair_mass_diverted_kg) ??
      extractNumeric(sustFindings.device_mass_diverted_kg),
    recycleMassRecoveredKg: extractNumeric(sustEst.recycle_mass_recovered_kg),
    materialRecoverySummary: String(
      matPotential.summary || 'Certified R2v3/WEEE material recovery pathway.'
    ),
    isEstimated: true,
    assumptions: agents.sustainability?.assumptions || [],
    source:
      agents.sustainability?.evidence_sources?.join(', ') ||
      'services/sustainability_service.py',
  };

  const confirmedFacts = (raw.confirmed_facts || {}) as Record<string, unknown>;
  const memoryCtx = (raw.memory_context ||
    modelEstimates.memory_context ||
    null) as MemoryContext | null;

  return {
    analysis_id: String(raw.analysis_id || ''),
    status: String(raw.status || 'COMPLETE'),
    device_category: (String(raw.device_category || requestPayload?.device_category || 'smartphone')
      .toLowerCase()
      .includes('laptop')
      ? 'laptop'
      : 'smartphone'),
    brand: (raw.brand as string | null) ?? requestPayload?.brand ?? null,
    model: (raw.model as string | null) ?? requestPayload?.model ?? null,
    symptom_description: String(
      confirmedFacts.symptom_description || requestPayload?.symptom_description || ''
    ),
    image_preview_url: requestPayload?.imagePreviewUrl ?? null,
    confirmed_facts: confirmedFacts,
    model_estimates: modelEstimates,
    agent_outputs: agents,
    final_recommendation: (raw.final_recommendation || 'PENDING') as AnalysisResponse['final_recommendation'],
    warnings: Array.isArray(raw.warnings) ? (raw.warnings as string[]) : [],
    created_at: String(raw.created_at || new Date().toISOString()),
    latency_ms: latencyMs,
    source_mode: sourceMode,
    memory_context: memoryCtx,
    cost_metrics: costMetrics,
    sustainability_metrics: sustainabilityMetrics,
  };
}

export function loadSavedHistory(): AnalysisResponse[] {
  try {
    const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? (parsed as AnalysisResponse[]) : [];
  } catch {
    return [];
  }
}

export function saveAssessmentToHistory(item: AnalysisResponse): AnalysisResponse[] {
  const existing = loadSavedHistory().filter((r) => r.analysis_id !== item.analysis_id);
  const compact: AnalysisResponse = {
    ...item,
    image_preview_url: item.image_preview_url?.startsWith('blob:') ? null : item.image_preview_url,
  };
  const updated = [compact, ...existing].slice(0, 20);
  try {
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(updated));
  } catch {
    // Ignore storage quota errors
  }
  return updated;
}

export const repairLoopApi = {
  async healthCheck(): Promise<{ ok: boolean; latencyMs: number }> {
    const start = performance.now();
    try {
      const res = await fetch('/health', { signal: AbortSignal.timeout(1200) });
      return { ok: res.ok, latencyMs: Math.round(performance.now() - start) };
    } catch {
      return { ok: false, latencyMs: Math.round(performance.now() - start) };
    }
  },

  async analyzeDevice(
    payload: AnalysisRequestPayload,
    options: { instantDemo: boolean; presetId?: string } = { instantDemo: false }
  ): Promise<AnalysisResponse> {
    const start = performance.now();

    if (options.instantDemo) {
      if (!payload.brand?.trim() || !payload.model?.trim()) {
        const clarify = DEMO_PRESETS.find((p) => p.id === 'missing-model-edge-case')!;
        return {
          ...clarify.response,
          device_category: payload.device_category,
          symptom_description: payload.symptom_description,
          image_preview_url: payload.imagePreviewUrl ?? null,
          latency_ms: Math.max(12, Math.round(performance.now() - start)),
          source_mode: 'instant-demo',
        };
      }

      const lowerSym = payload.symptom_description.toLowerCase();
      const matchedPreset =
        DEMO_PRESETS.find((p) => p.id === options.presetId) ??
        (lowerSym.includes('swollen') ||
        lowerSym.includes('hot') ||
        payload.device_category === 'laptop'
          ? DEMO_PRESETS[1]
          : DEMO_PRESETS[0]);

      return {
        ...matchedPreset.response,
        analysis_id: `rl-demo-${Date.now().toString(36)}`,
        device_category: payload.device_category,
        brand: payload.brand || matchedPreset.response.brand,
        model: payload.model || matchedPreset.response.model,
        symptom_description: payload.symptom_description,
        image_preview_url: payload.imagePreviewUrl ?? null,
        latency_ms: Math.max(14, Math.round(performance.now() - start)),
        source_mode: 'instant-demo',
      };
    }

    // Real FastAPI backend path (/api/v1/analyze)
    const formData = new FormData();
    formData.append('device_category', payload.device_category);
    if (payload.brand?.trim()) formData.append('brand', payload.brand.trim());
    if (payload.model?.trim()) formData.append('model', payload.model.trim());
    formData.append('symptom_description', payload.symptom_description.trim());
    formData.append('user_id', payload.user_id?.trim() || 'guest');
    if (payload.image) formData.append('image', payload.image);

    const res = await fetch('/api/v1/analyze', {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) {
      const errBody = await parseJsonSafe<{ detail?: string; error?: string }>(res).catch(
        () => ({}) as { detail?: string; error?: string }
      );
      throw new ApiError(
        errBody.detail || errBody.error || `Backend returned ${res.status}`,
        res.status,
        errBody
      );
    }

    const raw = await parseJsonSafe<Record<string, unknown>>(res);
    return normalizeBackendAnalysis(
      raw,
      payload,
      Math.round(performance.now() - start),
      'live-api'
    );
  },

  async getAnalysis(analysisId: string): Promise<AnalysisResponse> {
    const start = performance.now();
    const res = await fetch(`/api/v1/analysis/${encodeURIComponent(analysisId)}`);
    if (!res.ok) {
      throw new ApiError(`Failed to fetch analysis ${analysisId}`, res.status);
    }
    const raw = await parseJsonSafe<Record<string, unknown>>(res);
    return normalizeBackendAnalysis(
      raw,
      undefined,
      Math.round(performance.now() - start),
      'live-api'
    );
  },

  async queryResources(
    query: string,
    liveBackendOnline: boolean
  ): Promise<{
    parts: PartRecord[];
    guides: GuideRecord[];
    services: ServiceResourceRecord[];
    fromLiveBackend: boolean;
  }> {
    const q = query.trim().toLowerCase();
    let parts: PartRecord[] = [];
    let guides: GuideRecord[] = [];
    let fromLive = false;

    if (liveBackendOnline) {
      try {
        const [partsRes, guidesRes] = await Promise.all([
          fetch(`/api/v1/resources/parts${q ? `?q=${encodeURIComponent(query)}` : ''}`),
          fetch(`/api/v1/resources/guides${q ? `?q=${encodeURIComponent(query)}&use_kb=true` : ''}`),
        ]);
        if (partsRes.ok && guidesRes.ok) {
          const partsJson = await parseJsonSafe<{ sqlite_results?: Record<string, unknown>[] }>(
            partsRes
          );
          const guidesJson = await parseJsonSafe<{ sqlite_results?: Record<string, unknown>[] }>(
            guidesRes
          );
          const rawParts = partsJson.sqlite_results || [];
          const rawGuides = guidesJson.sqlite_results || [];
          if (rawParts.length > 0 || rawGuides.length > 0) {
            fromLive = true;
            parts = rawParts.map((p) => {
              const priceObj = p.price as { value?: number } | null;
              const val = typeof priceObj?.value === 'number' ? priceObj.value : null;
              return {
                part_id: (p.part_id as number | string) ?? 'N/A',
                device_model: String(p.device_model || 'Unknown'),
                part_name: String(p.part_name || 'Part'),
                compatibility_status: (p.compatibility_status || 'unknown') as PartRecord['compatibility_status'],
                price_value: val,
                price_min: val,
                price_max: val,
                currency: String(p.currency || 'USD'),
                supplier: String(p.supplier || 'Catalog'),
                source: String(p.source || 'sqlite'),
                date_checked: String(p.date_checked || ''),
              };
            });
            guides = rawGuides.map((g) => ({
              guide_id: (g.guide_id as number | string) ?? 'N/A',
              device_model: String(g.device_model || 'Unknown'),
              issue: String(g.issue || 'Repair Guide'),
              procedure_summary: String(g.procedure_summary || ''),
              source_url: String(g.source_url || ''),
              date_checked: String(g.date_checked || ''),
            }));
          }
        }
      } catch {
        fromLive = false;
      }
    }

    if (!fromLive) {
      parts = VERIFIED_PARTS.filter(
        (p) =>
          !q ||
          p.device_model.toLowerCase().includes(q) ||
          p.part_name.toLowerCase().includes(q) ||
          p.compatibility_status.toLowerCase().includes(q)
      );
      guides = VERIFIED_GUIDES.filter(
        (g) =>
          !q ||
          g.device_model.toLowerCase().includes(q) ||
          g.issue.toLowerCase().includes(q) ||
          g.procedure_summary.toLowerCase().includes(q)
      );
    }

    const services = VERIFIED_SERVICE_RESOURCES.filter(
      (s) =>
        !q ||
        s.name.toLowerCase().includes(q) ||
        s.device_scope.toLowerCase().includes(q) ||
        s.guidance.toLowerCase().includes(q)
    );

    return { parts, guides, services, fromLiveBackend: fromLive };
  },

  getPdfExportUrl(analysisId: string): string {
    return `/api/v1/export/pdf?analysis_id=${encodeURIComponent(analysisId)}`;
  },

  getQrExportUrl(analysisId: string): string {
    return `/api/v1/export/qr?analysis_id=${encodeURIComponent(analysisId)}`;
  },
};
