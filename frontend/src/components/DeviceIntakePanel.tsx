import { useEffect, useState, type DragEvent } from 'react';
import {
  AlertCircle,
  Image as ImageIcon,
  Laptop,
  RefreshCw,
  Smartphone,
  Upload,
  X,
  Zap,
} from 'lucide-react';
import { DEMO_PRESETS } from '../data/demoScenarios';
import type { AnalysisRequestPayload, DeviceCategory } from '../types/repairloop';

interface DeviceIntakePanelProps {
  onSubmitAssessment: (
    payload: AnalysisRequestPayload,
    options: { instantDemo: boolean; presetId?: string }
  ) => Promise<unknown>;
  backendOnline: boolean;
  isRunning: boolean;
  errorMsg: string | null;
  syncedBrand?: string | null;
  syncedModel?: string | null;
}

const ALLOWED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const MAX_BYTES = 10 * 1024 * 1024;

export function DeviceIntakePanel({
  onSubmitAssessment,
  backendOnline,
  isRunning,
  errorMsg,
  syncedBrand,
  syncedModel,
}: DeviceIntakePanelProps) {
  const [category, setCategory] = useState<DeviceCategory>('smartphone');
  const [brand, setBrand] = useState('Apple');
  const [model, setModel] = useState('iPhone 13');
  const [symptoms, setSymptoms] = useState(
    'The screen is cracked across the lower half; touch sometimes does not respond.'
  );
  const [userId, setUserId] = useState('alex-first-time');
  const [useInstantDemo, setUseInstantDemo] = useState(!backendOnline);

  useEffect(() => {
    if (syncedBrand) setBrand(syncedBrand);
    if (syncedModel) setModel(syncedModel);
  }, [syncedBrand, syncedModel]);

  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const validateAndAttachFile = (file: File | null) => {
    setUploadError(null);
    if (!file) {
      setImageFile(null);
      setImagePreview(null);
      return;
    }
    if (!ALLOWED_TYPES.has(file.type)) {
      setUploadError(
        `Unsupported format '${file.type || 'unknown'}'. Upload a JPEG, PNG, or WEBP image.`
      );
      return;
    }
    if (file.size === 0 || file.size > MAX_BYTES) {
      setUploadError('Image must be non-empty and under 10 MB.');
      return;
    }
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const handleDrop = (e: DragEvent<HTMLLabelElement>) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0] ?? null;
    validateAndAttachFile(file);
  };

  const handleRunPreset = async (presetId: string) => {
    const preset = DEMO_PRESETS.find((p) => p.id === presetId);
    if (!preset) return;
    setCategory(preset.payload.device_category);
    setBrand(preset.payload.brand ?? '');
    setModel(preset.payload.model ?? '');
    setSymptoms(preset.payload.symptom_description);
    setUserId(preset.payload.user_id ?? 'kushal-repeat-maker');
    await onSubmitAssessment(
      { ...preset.payload, image: imageFile, imagePreviewUrl: imagePreview },
      { instantDemo: true, presetId }
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (symptoms.trim().length < 3) {
      setUploadError('Please enter at least 3 characters describing the symptoms.');
      return;
    }
    await onSubmitAssessment(
      {
        device_category: category,
        brand,
        model,
        symptom_description: symptoms,
        user_id: userId,
        image: imageFile,
        imagePreviewUrl: imagePreview,
      },
      { instantDemo: useInstantDemo || !backendOnline }
    );
  };

  return (
    <div className="space-y-5">
      {/* Preset Quick-Load Strip */}
      <div className="rounded-2xl border border-white/12 bg-surface p-4 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-emerald">
              SAMPLE TRIAGE PRESETS
            </span>
            <h3 className="font-display text-sm font-bold text-ivory">
              Instant Scenario Loaders
            </h3>
          </div>
          <button
            type="button"
            onClick={() => setUseInstantDemo((prev) => !prev)}
            className={`rounded-lg border px-3 py-1.5 font-mono text-[11px] font-semibold transition cursor-pointer ${
              !useInstantDemo && backendOnline
                ? 'border-emerald bg-emerald text-charcoal'
                : 'border-white/15 bg-surface-elevated text-sage hover:text-ivory'
            }`}
          >
            {!useInstantDemo && backendOnline
              ? 'LIVE FASTAPI (/api/v1/analyze)'
              : 'INSTANT DEMO MODE (<1s)'}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
          {DEMO_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() => handleRunPreset(preset.id)}
              disabled={isRunning}
              className="group rounded-xl border border-white/10 bg-surface-elevated p-3 text-left transition hover:border-emerald/55 hover:bg-forest/70 disabled:opacity-50 cursor-pointer"
            >
              <div className="flex items-center justify-between gap-1">
                <span className="font-display text-xs font-bold text-ivory group-hover:text-emerald">
                  {preset.label}
                </span>
                <Zap className="h-3 w-3 text-copper" />
              </div>
              <p className="mt-0.5 text-[11px] text-sage">{preset.subtitle}</p>
              <span className="mt-2 inline-block rounded-md border border-white/10 bg-charcoal-green px-2 py-0.5 font-mono text-[10px] font-medium text-copper">
                {preset.badge}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Main Device Intake Form */}
      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-2xl border border-white/12 bg-surface p-6 shadow-sm"
      >
        <div className="flex items-center justify-between border-b border-white/10 pb-3">
          <div>
            <h3 className="font-display text-lg font-bold text-ivory">Device Intake</h3>
            <p className="text-xs text-sage">
              Supply photo &amp; symptoms for evidence-grounded triage
            </p>
          </div>
          <span className="rounded-lg border border-white/10 bg-charcoal-green px-2.5 py-1 font-mono text-[10px] text-emerald">
            POST /api/v1/analyze
          </span>
        </div>

        {/* Category Selector */}
        <div className="grid grid-cols-2 gap-2.5">
          {(
            [
              { id: 'smartphone', label: 'Smartphone', Icon: Smartphone },
              { id: 'laptop', label: 'Laptop', Icon: Laptop },
            ] as const
          ).map(({ id, label, Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setCategory(id)}
              className={`flex items-center justify-center gap-2 rounded-xl py-2.5 font-display text-xs font-bold transition cursor-pointer ${
                category === id
                  ? 'bg-emerald text-charcoal shadow-sm'
                  : 'border border-white/12 bg-charcoal-green text-sage hover:bg-surface-elevated hover:text-ivory'
              }`}
            >
              <Icon className="h-4 w-4" />
              {label}
            </button>
          ))}
        </div>

        {/* Brand & Model */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <label htmlFor="intake-brand" className="block text-xs font-semibold text-sage">
            Brand
            <input
              id="intake-brand"
              name="brand"
              type="text"
              value={brand}
              onChange={(e) => setBrand(e.target.value)}
              placeholder="e.g. Apple, Lenovo, Google"
              className="mt-1 w-full rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-sm text-ivory placeholder:text-softgray focus:border-emerald focus:bg-charcoal focus:outline-none"
            />
          </label>
          <label htmlFor="intake-model" className="block text-xs font-semibold text-sage">
            Model
            <input
              id="intake-model"
              name="model"
              type="text"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="e.g. iPhone 13, ThinkPad T14"
              className="mt-1 w-full rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-sm text-ivory placeholder:text-softgray focus:border-emerald focus:bg-charcoal focus:outline-none"
            />
          </label>
        </div>

        {/* Hindsight Memory Profile */}
        <label htmlFor="intake-user-id" className="block text-xs font-semibold text-sage">
          Hindsight Profile ID
          <select
            id="intake-user-id"
            name="user_id"
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-sm text-ivory focus:border-emerald focus:bg-charcoal focus:outline-none"
          >
            <option value="alex-first-time">Profile A: Alex — First-Time User (Interaction 1)</option>
            <option value="priya-returning">Profile B: Priya — Returning User (Interaction 5+)</option>
            <option value="kushal-repeat-maker">kushal-repeat-maker (Returning DIY Profile)</option>
            <option value="guest">guest (Anonymous Session)</option>
          </select>
        </label>

        {/* Symptom Description */}
        <label htmlFor="intake-symptoms" className="block text-xs font-semibold text-sage">
          Symptom Description *
          <textarea
            id="intake-symptoms"
            name="symptom_description"
            rows={3}
            required
            minLength={3}
            value={symptoms}
            onChange={(e) => setSymptoms(e.target.value)}
            placeholder="Describe visible damage, charging issues, thermal heat, or liquid exposure..."
            className="mt-1 w-full rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-sm text-ivory placeholder:text-softgray focus:border-emerald focus:bg-charcoal focus:outline-none"
          />
        </label>

        {/* Drag & Drop Image Upload */}
        <div>
          <label
            htmlFor="intake-image-upload"
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed p-4 text-center transition ${
              isDragging
                ? 'border-emerald bg-emerald/15'
                : 'border-white/20 bg-charcoal-green/80 hover:border-emerald/50 hover:bg-surface-elevated'
            }`}
          >
            <Upload className="mb-1.5 h-5 w-5 text-emerald" />
            <span className="text-xs font-semibold text-ivory">
              {imageFile ? imageFile.name : 'Drag & drop or click to upload device photo'}
            </span>
            <span className="mt-0.5 font-mono text-[10px] text-sage">
              JPEG · PNG · WEBP (Max 10 MB)
            </span>
            <input
              id="intake-image-upload"
              name="image"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="sr-only"
              onChange={(e) => validateAndAttachFile(e.target.files?.[0] ?? null)}
            />
          </label>

          {imagePreview && (
            <div className="relative mt-2.5 overflow-hidden rounded-xl border border-white/15 bg-charcoal">
              <img
                src={imagePreview}
                alt="Uploaded device preview"
                className="h-36 w-full object-contain"
              />
              <button
                type="button"
                onClick={() => validateAndAttachFile(null)}
                aria-label="Remove uploaded image"
                className="absolute right-2 top-2 rounded-lg bg-charcoal/85 p-1.5 text-ivory hover:bg-charcoal cursor-pointer"
              >
                <X className="h-3.5 w-3.5" />
              </button>
              <div className="flex items-center gap-1.5 bg-charcoal/90 px-3 py-1.5 font-mono text-[10px] text-sage">
                <ImageIcon className="h-3 w-3 text-emerald" />
                {imageFile?.name} · {Math.round((imageFile?.size || 0) / 1024)} KB
              </div>
            </div>
          )}
        </div>

        {(uploadError || errorMsg) && (
          <div className="flex items-start gap-2 rounded-xl border border-red-400/40 bg-red-950/60 p-3 text-xs text-red-200">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
            <span>{uploadError || errorMsg}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={isRunning}
          className="flex w-full items-center justify-center gap-2 rounded-xl bg-emerald py-3 font-display text-sm font-bold text-charcoal shadow-md transition hover:brightness-110 disabled:opacity-60 cursor-pointer"
        >
          <RefreshCw className={`h-4 w-4 ${isRunning ? 'animate-spin' : ''}`} />
          {isRunning ? 'Orchestrating Multi-Agent Pipeline…' : 'Run Multi-Agent Assessment'}
        </button>
      </form>
    </div>
  );
}
