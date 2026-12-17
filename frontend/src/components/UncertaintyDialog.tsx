import { useState } from 'react';
import { AnimatePresence, motion } from 'motion/react';
import { AlertCircle, HelpCircle, X } from 'lucide-react';
import type { AnalysisResponse } from '../types/repairloop';

interface UncertaintyDialogProps {
  open: boolean;
  analysis: AnalysisResponse | null;
  onClose: () => void;
  onSubmitClarification: (brand: string, model: string) => void;
}

export function UncertaintyDialog({
  open,
  analysis,
  onClose,
  onSubmitClarification,
}: UncertaintyDialogProps) {
  const [brand, setBrand] = useState(analysis?.brand || 'Google');
  const [model, setModel] = useState(analysis?.model || 'Pixel 7');

  return (
    <AnimatePresence>
      {open && analysis && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="uncertainty-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/85 p-4 backdrop-blur-sm"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.94, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 8 }}
            transition={{ type: 'spring', stiffness: 300, damping: 28 }}
            className="w-full max-w-lg rounded-2xl border border-copper/45 bg-surface p-6 text-ivory shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-copper/20 text-copper">
                  <HelpCircle className="h-5 w-5" />
                </span>
                <div>
                  <h2 id="uncertainty-dialog-title" className="font-display text-lg font-bold text-ivory">
                    Clarification Required — Zero Fabrication Guard
                  </h2>
                  <p className="font-mono text-xs text-sage">
                    STATUS: {analysis.status}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                aria-label="Close clarification dialog"
                className="rounded-lg p-1.5 text-sage hover:bg-surface-elevated hover:text-ivory cursor-pointer"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 rounded-xl border border-copper/35 bg-charcoal-green p-3.5 text-xs leading-relaxed text-ivory/90">
              <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-copper">
                <AlertCircle className="h-4 w-4 text-copper" />
                Why RepairLoop AI paused instead of guessing:
              </div>
              <ul className="list-disc space-y-1 pl-4 text-sage">
                {analysis.warnings.map((w, idx) => (
                  <li key={idx}>{w}</li>
                ))}
              </ul>
            </div>

            <form
              className="mt-5 space-y-3"
              onSubmit={(e) => {
                e.preventDefault();
                onSubmitClarification(brand.trim(), model.trim());
              }}
            >
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <label htmlFor="clarify-brand" className="block text-xs font-semibold text-sage">
                  Device Brand
                  <input
                    id="clarify-brand"
                    name="clarify_brand"
                    type="text"
                    required
                    value={brand}
                    onChange={(e) => setBrand(e.target.value)}
                    placeholder="e.g. Apple, Google, Lenovo"
                    className="mt-1 w-full rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-sm text-ivory focus:border-emerald focus:bg-charcoal focus:outline-none"
                  />
                </label>
                <label htmlFor="clarify-model" className="block text-xs font-semibold text-sage">
                  Exact Model
                  <input
                    id="clarify-model"
                    name="clarify_model"
                    type="text"
                    required
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                    placeholder="e.g. Pixel 7, iPhone 13"
                    className="mt-1 w-full rounded-xl border border-white/15 bg-charcoal-green px-3 py-2 text-sm text-ivory focus:border-emerald focus:bg-charcoal focus:outline-none"
                  />
                </label>
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="rounded-xl border border-white/15 px-4 py-2 text-xs font-semibold text-sage hover:bg-surface-elevated hover:text-ivory cursor-pointer"
                >
                  Keep Uncertain Report
                </button>
                <button
                  type="submit"
                  className="rounded-xl bg-emerald px-4 py-2 text-xs font-bold text-charcoal hover:brightness-110 cursor-pointer"
                >
                  Supply Model &amp; Re-Run
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
