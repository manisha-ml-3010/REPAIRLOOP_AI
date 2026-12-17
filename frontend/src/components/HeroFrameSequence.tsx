import { useEffect, useRef, useState } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { ArrowDown, ArrowRight, Cpu, Layers, ShieldCheck } from 'lucide-react';
import { ThreeHeroCore } from './ThreeHeroCore';

gsap.registerPlugin(ScrollTrigger);

const TOTAL_FRAMES = 192;
const KEYFRAME_INDICES = [0, 15, 31, 47, 63, 79, 95, 111, 127, 143, 159, 175, 191];

function frameUrl(zeroBasedIndex: number): string {
  const frameNum = Math.min(TOTAL_FRAMES, Math.max(1, zeroBasedIndex + 1));
  return `/frames/ezgif-frame-${String(frameNum).padStart(3, '0')}.jpg`;
}

interface HeroFrameSequenceProps {
  onAnalyzeDevice: () => void;
  onExploreTechnology: () => void;
  lenisRef: React.MutableRefObject<Lenis | null>;
}

export function HeroFrameSequence({
  onAnalyzeDevice,
  onExploreTechnology,
  lenisRef,
}: HeroFrameSequenceProps) {
  const sectionRef = useRef<HTMLElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imagesRef = useRef<(HTMLImageElement | null)[]>(Array(TOTAL_FRAMES).fill(null));
  const currentFrameRef = useRef(0);
  const progressRef = useRef(0);

  // Direct DOM refs so scrolling across all 192 frames causes ZERO React re-renders
  const frameCounterRef = useRef<HTMLSpanElement | null>(null);
  const progressFillRef = useRef<HTMLDivElement | null>(null);
  const loadedCounterRef = useRef<HTMLSpanElement | null>(null);

  const [essentialsReady, setEssentialsReady] = useState(false);
  const [stageIndex, setStageIndex] = useState<0 | 1 | 2>(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    const section = sectionRef.current;
    if (!canvas || !section) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let rafPending = false;
    let loadedCount = 0;

    const drawFrame = (frameIdx: number) => {
      const clamped = Math.min(TOTAL_FRAMES - 1, Math.max(0, frameIdx));
      let img = imagesRef.current[clamped];
      if (!img || !img.complete || img.naturalWidth === 0) {
        for (let offset = 1; offset < TOTAL_FRAMES; offset++) {
          const prev = imagesRef.current[clamped - offset];
          if (prev && prev.complete && prev.naturalWidth > 0) {
            img = prev;
            break;
          }
          const next = imagesRef.current[clamped + offset];
          if (next && next.complete && next.naturalWidth > 0) {
            img = next;
            break;
          }
        }
      }
      if (!img || !img.complete || img.naturalWidth === 0) return;

      const cw = canvas.width;
      const ch = canvas.height;
      const iw = img.naturalWidth;
      const ih = img.naturalHeight;
      const scale = Math.max(cw / iw, ch / ih);
      const dw = iw * scale;
      const dh = ih * scale;
      const dx = (cw - dw) / 2;
      const dy = (ch - dh) / 2;

      ctx.clearRect(0, 0, cw, ch);
      ctx.drawImage(img, dx, dy, dw, dh);
    };

    const scheduleDraw = (frameIdx: number) => {
      if (rafPending) return;
      rafPending = true;
      requestAnimationFrame(() => {
        rafPending = false;
        drawFrame(frameIdx);
      });
    };

    const resizeCanvas = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      drawFrame(currentFrameRef.current);
    };
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);

    // Phase A: Reset cache cleanly for StrictMode double-mount safety and load essential keyframes
    let cancelled = false;
    imagesRef.current = Array(TOTAL_FRAMES).fill(null);
    const loadedSet = new Set<number>();
    let essentialLoaded = 0;

    const markLoaded = (idx: number, isEssential: boolean) => {
      if (cancelled || loadedSet.has(idx)) return;
      loadedSet.add(idx);
      loadedCount += 1;
      if (loadedCounterRef.current) {
        loadedCounterRef.current.textContent = `${loadedCount}/${TOTAL_FRAMES}`;
      }
      if (idx === 0 || idx === currentFrameRef.current) {
        scheduleDraw(currentFrameRef.current);
      }
      if (isEssential) {
        essentialLoaded += 1;
        if (essentialLoaded >= Math.min(4, KEYFRAME_INDICES.length)) {
          setEssentialsReady(true);
        }
      }
    };

    const loadFrame = (idx: number, isEssential: boolean) => {
      if (cancelled || imagesRef.current[idx] !== null) return;
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => markLoaded(idx, isEssential);
      img.onerror = () => {
        if (isEssential) {
          essentialLoaded += 1;
          if (essentialLoaded >= Math.min(4, KEYFRAME_INDICES.length)) {
            setEssentialsReady(true);
          }
        }
      };
      img.src = frameUrl(idx);
      imagesRef.current[idx] = img;
      if (img.complete && img.naturalWidth > 0) {
        markLoaded(idx, isEssential);
      }
    };

    KEYFRAME_INDICES.forEach((idx) => loadFrame(idx, true));

    // Phase B: Stream remaining frames cleanly in prioritized batches without flooding network
    const remainingIndices = Array.from({ length: TOTAL_FRAMES }, (_, i) => i).filter(
      (i) => !KEYFRAME_INDICES.includes(i)
    );
    let cursor = 0;
    let batchTimer = 0;

    const loadNextBatch = () => {
      if (cancelled || cursor >= remainingIndices.length) return;
      const batch = remainingIndices.slice(cursor, cursor + 12);
      cursor += 12;
      batch.forEach((idx) => loadFrame(idx, false));
      batchTimer = window.setTimeout(loadNextBatch, 35);
    };
    batchTimer = window.setTimeout(loadNextBatch, 60);

    // Lenis smooth scroll synchronized directly to GSAP ticker
    const lenis = new Lenis({
      duration: prefersReducedMotion ? 0.01 : 1.15,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: !prefersReducedMotion,
    });
    lenisRef.current = lenis;

    lenis.on('scroll', ScrollTrigger.update);
    const tickerCallback = (time: number) => {
      lenis.raf(time * 1000);
    };
    gsap.ticker.add(tickerCallback);
    gsap.ticker.lagSmoothing(0);

    const st = ScrollTrigger.create({
      trigger: section,
      start: 'top top',
      end: 'bottom bottom',
      scrub: prefersReducedMotion ? false : 0.25,
      onUpdate: (self) => {
        const p = Math.min(1, Math.max(0, self.progress));
        progressRef.current = p;

        // 0% -> Frame 0 (1), 50% -> Frame 95 (96), 100% -> Frame 191 (192)
        const targetFrame = Math.round(p * (TOTAL_FRAMES - 1));
        if (targetFrame !== currentFrameRef.current) {
          currentFrameRef.current = targetFrame;
          scheduleDraw(targetFrame);
        }

        if (frameCounterRef.current) {
          frameCounterRef.current.textContent = `FRAME ${String(targetFrame + 1).padStart(3, '0')} / ${TOTAL_FRAMES}`;
        }
        if (progressFillRef.current) {
          progressFillRef.current.style.width = `${Math.max(2, p * 100)}%`;
        }

        const nextStage: 0 | 1 | 2 = p < 0.34 ? 0 : p < 0.68 ? 1 : 2;
        setStageIndex((prev) => (prev === nextStage ? prev : nextStage));
      },
    });

    return () => {
      cancelled = true;
      window.clearTimeout(batchTimer);
      st.kill();
      gsap.ticker.remove(tickerCallback);
      lenis.destroy();
      lenisRef.current = null;
      window.removeEventListener('resize', resizeCanvas);
    };
  }, [lenisRef]);

  return (
    <section
      id="hero"
      ref={sectionRef}
      aria-label="RepairLoop AI 192-Frame Scroll-Driven Diagnostic Sequence"
      className="relative h-[300vh] bg-charcoal text-ivory"
    >
      <div className="sticky top-0 h-screen w-full overflow-hidden">
        {/* 192-Frame Scroll-Scrubbed Canvas */}
        <canvas
          ref={canvasRef}
          className="absolute inset-0 h-full w-full brightness-[0.82] contrast-[1.06]"
        />

        {/* Deep Charcoal & Emerald Cinematic Vignettes */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-charcoal/90 via-charcoal/45 to-charcoal/20"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-b from-charcoal/70 via-transparent to-charcoal/92"
        />

        {/* 3D Holographic Rings, Fine Wireframe & Particles */}
        <ThreeHeroCore progressRef={progressRef} />

        {/* Elegant Loading Indicator until essential frames decode */}
        {!essentialsReady && (
          <div className="absolute right-6 top-24 z-30 inline-flex items-center gap-2 rounded-full border border-white/15 bg-charcoal/85 px-3.5 py-1.5 font-mono text-[11px] text-sage backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-emerald animate-ping" />
            Loading optical keyframes…
          </div>
        )}

        {/* Choreographed Editorial Overlay Content */}
        <div className="relative z-20 mx-auto flex h-full max-w-7xl flex-col justify-between px-6 pb-8 pt-28 sm:px-10">
          <div className="my-auto max-w-xl">
            {/* Stage Pill */}
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-emerald/35 bg-forest/70 px-3.5 py-1.5 font-mono text-[11px] uppercase tracking-[0.14em] text-sage backdrop-blur-md">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald" />
              <span>
                {stageIndex === 0 && 'CIRCULAR INTELLIGENCE · STAGE 01'}
                {stageIndex === 1 && 'OPTICAL DIAGNOSTICS · STAGE 02'}
                {stageIndex === 2 && 'VERIFIED DECISION ENGINE · STAGE 03'}
              </span>
            </div>

            {stageIndex === 0 && (
              <div className="space-y-5">
                <h1 className="font-display text-4xl font-extrabold leading-[1.04] tracking-tight text-ivory sm:text-6xl">
                  Give Every Device <br />
                  <span className="text-emerald">A Second Life.</span>
                </h1>
                <p className="max-w-lg text-base leading-relaxed text-ivory/80 sm:text-lg">
                  An intelligent repair ecosystem transforming electronic damage into actionable{' '}
                  <span className="font-semibold text-ivory">repair, reuse, and recycling</span>{' '}
                  decisions.
                </p>
              </div>
            )}

            {stageIndex === 1 && (
              <div className="space-y-5">
                <h2 className="font-display text-4xl font-extrabold leading-[1.04] tracking-tight text-ivory sm:text-6xl">
                  Visual Evidence. <br />
                  <span className="text-copper">Zero Guesswork.</span>
                </h2>
                <p className="max-w-lg text-base leading-relaxed text-ivory/80 sm:text-lg">
                  Separates directly observed surface damage from unconfirmed internal faults—with
                  automated lithium-ion safety gates and Hindsight memory.
                </p>
                <div className="flex flex-wrap gap-2 pt-1 font-mono text-[11px] text-sage">
                  <span className="rounded-lg border border-white/12 bg-charcoal/70 px-3 py-1.5 backdrop-blur-md">
                    <Cpu className="mr-1.5 inline h-3.5 w-3.5 text-emerald" />
                    6-STAGE LANGGRAPH PIPELINE
                  </span>
                  <span className="rounded-lg border border-white/12 bg-charcoal/70 px-3 py-1.5 backdrop-blur-md">
                    <Layers className="mr-1.5 inline h-3.5 w-3.5 text-copper" />
                    VISIBLE VS. UNCONFIRMED
                  </span>
                </div>
              </div>
            )}

            {stageIndex === 2 && (
              <div className="space-y-5">
                <h2 className="font-display text-4xl font-extrabold leading-[1.04] tracking-tight text-ivory sm:text-6xl">
                  Repair, Reuse, <br />
                  <span className="text-emerald">or Recycle Smarter.</span>
                </h2>
                <p className="max-w-lg text-base leading-relaxed text-ivory/80 sm:text-lg">
                  Compare labeled cost estimates against avoided kg CO₂e, browse verified parts,
                  and export a 1-page Technician Intake PDF with scannable QR handoff.
                </p>
              </div>
            )}

            {/* Primary & Secondary CTAs */}
            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <button
                type="button"
                onClick={onAnalyzeDevice}
                className="inline-flex items-center gap-2 rounded-xl bg-emerald px-5 py-3 font-display text-sm font-bold text-charcoal shadow-lg transition hover:brightness-110 cursor-pointer"
              >
                Analyze Your Device
                <ArrowRight className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={onExploreTechnology}
                className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 font-display text-sm font-semibold text-ivory backdrop-blur-md transition hover:bg-white/10 cursor-pointer"
              >
                Explore the Technology
                <ArrowDown className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Bottom Scroll Telemetry Strip */}
          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-white/12 pt-4">
            <div className="flex items-center gap-3.5">
              <span
                ref={frameCounterRef}
                className="font-mono text-xs font-medium text-ivory/80"
              >
                FRAME 001 / {TOTAL_FRAMES}
              </span>
              <div className="h-1 w-36 overflow-hidden rounded-full bg-white/15 sm:w-56">
                <div
                  ref={progressFillRef}
                  className="h-full rounded-full bg-gradient-to-r from-emerald to-copper"
                  style={{ width: '2%' }}
                />
              </div>
              <span className="hidden font-mono text-[11px] text-sage sm:inline">
                CACHE <span ref={loadedCounterRef}>0/{TOTAL_FRAMES}</span>
              </span>
            </div>

            <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-softgray">
              SCROLL TO SCRUB · REVERSES UPWARD · GSAP + LENIS
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
