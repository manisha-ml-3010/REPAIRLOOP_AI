export type AgentStatus = 'SUCCESS' | 'INCOMPLETE' | 'CLARIFICATION_REQUIRED' | 'FAILED';

export type ExecutionNodeState =
  | 'Waiting'
  | 'Running'
  | 'Completed'
  | 'Failed'
  | 'Requires clarification';

export type RecommendedAction = 'REPAIR' | 'REUSE' | 'RECYCLE' | 'CLARIFICATION_REQUIRED' | 'PENDING';

export type DeviceCategory = 'smartphone' | 'laptop';

export type CompatibilityStatus = 'verified' | 'likely' | 'unknown' | 'incompatible';

export interface AgentOutputContract {
  analysis_id: string;
  agent_name: string;
  status: AgentStatus;
  findings: Record<string, unknown>;
  evidence_sources: string[];
  assumptions: string[];
  confidence_or_uncertainty: string;
  warnings: string[];
  timestamp: string;
}

export interface MemoryContext {
  memory_enabled?: boolean;
  mode?: string;
  user_id?: string;
  device_model?: string;
  interaction_count?: number;
  personalization_stage?: string;
  user_profile_memories?: string[];
  device_pattern_memories?: string[];
  preferred_skill_level?: string | null;
  preferred_budget_tier?: string | null;
  summary?: string;
}

export interface AnalysisRequestPayload {
  device_category: DeviceCategory;
  brand?: string;
  model?: string;
  symptom_description: string;
  user_id?: string;
  image?: File | null;
  imagePreviewUrl?: string | null;
}

export interface NormalizedCostMetrics {
  repairMinUsd: number | null;
  repairMaxUsd: number | null;
  reuseMinUsd: number;
  reuseMaxUsd: number;
  recycleCostUsd: number;
  currency: string;
  complexity: string;
  diySkillLevel: string;
  feasibility: string;
  isEstimated: boolean;
  source: string;
  dateChecked: string;
}

export interface NormalizedSustainabilityMetrics {
  repairCo2SavedKg: number | null;
  reuseCo2SavedKg: number | null;
  recycleCo2SavedKg: number | null;
  deviceMassKg: number | null;
  recycleMassRecoveredKg: number | null;
  materialRecoverySummary: string;
  isEstimated: boolean;
  assumptions: string[];
  source: string;
}

export interface AnalysisResponse {
  analysis_id: string;
  status: string;
  device_category: DeviceCategory;
  brand?: string | null;
  model?: string | null;
  symptom_description?: string;
  image_preview_url?: string | null;
  confirmed_facts: Record<string, unknown>;
  model_estimates: Record<string, unknown>;
  agent_outputs: Record<string, AgentOutputContract>;
  final_recommendation: RecommendedAction;
  warnings: string[];
  created_at: string;
  latency_ms?: number;
  source_mode?: 'live-api' | 'instant-demo';
  memory_context?: MemoryContext | null;
  cost_metrics?: NormalizedCostMetrics;
  sustainability_metrics?: NormalizedSustainabilityMetrics;
}

export interface PartRecord {
  part_id: string | number;
  device_model: string;
  part_name: string;
  compatibility_status: CompatibilityStatus;
  price_min?: number | null;
  price_max?: number | null;
  price_value?: number | null;
  currency: string;
  supplier: string;
  source: string;
  date_checked: string;
}

export interface GuideRecord {
  guide_id: string | number;
  device_model: string;
  issue: string;
  procedure_summary: string;
  source_url: string;
  date_checked: string;
}

export interface ServiceResourceRecord {
  id: string;
  name: string;
  resource_type: 'Service Center' | 'Certified Recycling';
  device_scope: string;
  guidance: string;
  verification_status: 'verified' | 'general_guidance';
  source: string;
  date_checked: string;
}

export interface DemoPreset {
  id: string;
  label: string;
  subtitle: string;
  badge: string;
  payload: AnalysisRequestPayload;
  response: AnalysisResponse;
}
