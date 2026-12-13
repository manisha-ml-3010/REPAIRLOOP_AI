"""Three.js RepairLoop Circular Intelligence Core + GSAP ScrollTrigger mounted cleanly over Streamlit."""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components


def mount_3d_ai_core(compact_mode: bool = False) -> None:
    """
    Mount a non-blocking, GPU-friendly Three.js + GSAP ScrollTrigger 3D Circular Intelligence Core
    into the parent Streamlit viewport, with automatic Canvas-2D 3D fallback when offline.
    """
    compact_flag = "true" if compact_mode else "false"
    html = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8" /></head>
    <body style="margin:0;padding:0;overflow:hidden;background:transparent;">
    <script>
    (function() {{
        const COMPACT_MODE = {compact_flag};
        let pWin, pDoc;
        try {{
            pWin = window.parent;
            pDoc = pWin.document;
            if (!pDoc || !pDoc.body) return;
        }} catch (e) {{
            return;
        }}

        const reducedMotion = pWin.matchMedia && pWin.matchMedia('(prefers-reduced-motion: reduce)').matches;

        // Smooth anchor helper used by floating pill navbar and Hero CTAs
        pWin.__repairloopScrollTo = function(targetId) {{
            const el = pDoc.getElementById(targetId);
            if (!el) return;
            el.scrollIntoView({{ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' }});
        }};

        // Detect actual scrollable Streamlit container
        function getScrollContainer() {{
            return (
                pDoc.querySelector('[data-testid="stAppViewContainer"]') ||
                pDoc.querySelector('section.main') ||
                pDoc.documentElement
            );
        }}

        function getScrollProgress() {{
            const scroller = getScrollContainer();
            if (!scroller) return 0;
            const top = scroller.scrollTop || pWin.scrollY || 0;
            const max = Math.max(1, (scroller.scrollHeight || 1) - (scroller.clientHeight || pWin.innerHeight || 1));
            return Math.min(1, Math.max(0, top / max));
        }}

        // Progressive viewport reveal + active nav section tracking
        function refreshScrollObservers() {{
            const scroller = getScrollContainer();
            pDoc.documentElement.classList.add('rl-reveal-ready');

            const targets = pDoc.querySelectorAll('[data-rl-reveal], [data-testid="stPlotlyChart"], .rl-card');
            if (pWin.__rlRevealObserver) {{
                pWin.__rlRevealObserver.disconnect();
            }}
            const io = new pWin.IntersectionObserver((entries) => {{
                entries.forEach((entry) => {{
                    if (entry.isIntersecting) {{
                        entry.target.classList.add('rl-in-view');
                    }}
                }});
            }}, {{
                root: scroller && scroller !== pDoc.documentElement ? scroller : null,
                threshold: 0.08,
                rootMargin: '0px 0px -30px 0px'
            }});
            targets.forEach((el) => {{
                if (!el.hasAttribute('data-rl-reveal')) {{
                    el.setAttribute('data-rl-reveal', '1');
                }}
                const rect = el.getBoundingClientRect();
                if (rect.top < (pWin.innerHeight || 900) * 0.96) {{
                    el.classList.add('rl-in-view');
                }}
                io.observe(el);
            }});
            pWin.__rlRevealObserver = io;

            const navLinks = pDoc.querySelectorAll('.rl-nav-pill[data-section-target]');
            if (navLinks.length) {{
                const sections = ['rl-sec-home', 'rl-sec-analyze', 'rl-sec-dashboard']
                    .map(id => pDoc.getElementById(id))
                    .filter(Boolean);
                let activeId = 'rl-sec-home';
                const midY = (pWin.innerHeight || 800) * 0.35;
                sections.forEach(sec => {{
                    const r = sec.getBoundingClientRect();
                    if (r.top <= midY) activeId = sec.id;
                }});
                navLinks.forEach(pill => {{
                    const t = pill.getAttribute('data-section-target');
                    if (t === activeId) pill.classList.add('active');
                    else pill.classList.remove('active');
                }});
            }}
        }}

        // If 3D engine is already mounted on parent window, only update mode & refresh observers (no rerun loops)
        if (pWin.__repairloop3d && pWin.__repairloop3d.initialized) {{
            pWin.__repairloop3d.setCompact(COMPACT_MODE);
            setTimeout(refreshScrollObservers, 120);
            setTimeout(refreshScrollObservers, 450);
            return;
        }}

        // Create fixed non-blocking canvas backdrop
        let canvas = pDoc.getElementById('rl-3d-canvas');
        if (!canvas) {{
            canvas = pDoc.createElement('canvas');
            canvas.id = 'rl-3d-canvas';
            canvas.style.position = 'fixed';
            canvas.style.inset = '0';
            canvas.style.width = '100vw';
            canvas.style.height = '100vh';
            canvas.style.zIndex = '0';
            canvas.style.pointerEvents = 'none';
            canvas.style.display = 'block';
            pDoc.body.prepend(canvas);
        }}

        const state = {{
            initialized: true,
            compact: COMPACT_MODE,
            mouseX: 0,
            mouseY: 0,
            smoothMouseX: 0,
            smoothMouseY: 0,
            hoverEnergy: 0,
            lastPointerMoveMs: 0,
            pointerActive: false,
            scrollProgress: 0,
            smoothScroll: 0,
            setCompact: function(flag) {{
                this.compact = flag;
            }}
        }};
        pWin.__repairloop3d = state;

        pWin.addEventListener('pointermove', (ev) => {{
            const w = pWin.innerWidth || 1280;
            const h = pWin.innerHeight || 720;
            state.mouseX = (ev.clientX / w - 0.5) * 2;
            state.mouseY = (ev.clientY / h - 0.5) * 2;
            state.lastPointerMoveMs = performance.now();
            state.pointerActive = true;
        }}, {{ passive: true }});

        pWin.addEventListener('pointerleave', () => {{
            state.pointerActive = false;
        }}, {{ passive: true }});

        function attachScrollListener() {{
            const scroller = getScrollContainer();
            const onScroll = () => {{
                state.scrollProgress = getScrollProgress();
                refreshScrollObservers();
            }};
            if (scroller && !scroller.__rlScrollBound) {{
                scroller.addEventListener('scroll', onScroll, {{ passive: true }});
                scroller.__rlScrollBound = true;
            }}
            pWin.addEventListener('scroll', onScroll, {{ passive: true }});
        }}

        function loadScript(src) {{
            return new Promise((resolve, reject) => {{
                if (pDoc.querySelector('script[src="' + src + '"]')) {{
                    resolve();
                    return;
                }}
                const s = pDoc.createElement('script');
                s.src = src;
                s.async = true;
                s.onload = resolve;
                s.onerror = reject;
                pDoc.head.appendChild(s);
            }});
        }}

        function startThreeEngine() {{
            const THREE = pWin.THREE;
            const gsap = pWin.gsap;
            const ScrollTrigger = pWin.ScrollTrigger;
            if (!THREE) return false;

            if (gsap && ScrollTrigger) {{
                gsap.registerPlugin(ScrollTrigger);
            }}

            const renderer = new THREE.WebGLRenderer({{
                canvas: canvas,
                alpha: true,
                antialias: true,
                powerPreference: 'high-performance'
            }});
            const dpr = Math.min(pWin.devicePixelRatio || 1, 1.5);
            renderer.setPixelRatio(dpr);
            renderer.setSize(pWin.innerWidth, pWin.innerHeight, false);

            const scene = new THREE.Scene();
            const camera = new THREE.PerspectiveCamera(48, pWin.innerWidth / pWin.innerHeight, 0.1, 100);
            camera.position.set(0, 0, 7.2);

            // Subtle 3D scene lighting for depth on core geometry
            const ambientLight = new THREE.AmbientLight(0x38bdf8, 0.7);
            scene.add(ambientLight);
            const corePointLight = new THREE.PointLight(0x00e5ff, 2.2, 18);
            corePointLight.position.set(0, 0, 2.5);
            scene.add(corePointLight);

            // Procedural radial glow sprite (zero external network texture requests)
            const spriteCanvas = pDoc.createElement('canvas');
            spriteCanvas.width = 64;
            spriteCanvas.height = 64;
            const sctx = spriteCanvas.getContext('2d');
            const grad = sctx.createRadialGradient(32, 32, 2, 32, 32, 30);
            grad.addColorStop(0, 'rgba(255,255,255,1)');
            grad.addColorStop(0.28, 'rgba(0,229,255,0.88)');
            grad.addColorStop(0.66, 'rgba(37,99,235,0.28)');
            grad.addColorStop(1, 'rgba(0,0,0,0)');
            sctx.fillStyle = grad;
            sctx.fillRect(0, 0, 64, 64);
            const particleTex = new THREE.CanvasTexture(spriteCanvas);

            const coreGroup = new THREE.Group();
            scene.add(coreGroup);

            // 1) Central Glowing Energy Core + Volumetric Halo Sprite
            const innerCoreGeo = new THREE.SphereGeometry(0.62, 24, 24);
            const innerCoreMat = new THREE.MeshBasicMaterial({{
                color: 0x00e5ff,
                transparent: true,
                opacity: 0.34,
                blending: THREE.AdditiveBlending
            }});
            const innerCore = new THREE.Mesh(innerCoreGeo, innerCoreMat);
            coreGroup.add(innerCore);

            const coreHaloMat = new THREE.SpriteMaterial({{
                map: particleTex,
                color: 0x14f1d9,
                transparent: true,
                opacity: 0.42,
                depthWrite: false,
                blending: THREE.AdditiveBlending
            }});
            const coreHalo = new THREE.Sprite(coreHaloMat);
            coreHalo.scale.set(3.4, 3.4, 1);
            coreGroup.add(coreHalo);

            // 2) Spherical Particle Lattice (~2,400 glowing cyan, electric-blue & teal particles)
            const sphereCount = 2400;
            const sphereBasePos = new Float32Array(sphereCount * 3);
            const spherePos = new Float32Array(sphereCount * 3);
            const sphereCol = new Float32Array(sphereCount * 3);
            const cCyan = new THREE.Color('#00E5FF');
            const cBlue = new THREE.Color('#2563EB');
            const cElectric = new THREE.Color('#38BDF8');
            const cTurq = new THREE.Color('#14F1D9');
            const cViolet = new THREE.Color('#8B5CF6');

            const circuitNodeIndices = [];
            for (let i = 0; i < sphereCount; i++) {{
                const phi = Math.acos(1 - 2 * (i + 0.5) / sphereCount);
                const theta = Math.PI * (1 + Math.sqrt(5)) * i;
                const radius = 1.98 + (Math.sin(i * 1.7) * 0.08);
                const x = radius * Math.sin(phi) * Math.cos(theta);
                const y = radius * Math.cos(phi);
                const z = radius * Math.sin(phi) * Math.sin(theta);

                sphereBasePos[i * 3] = x;
                sphereBasePos[i * 3 + 1] = y;
                sphereBasePos[i * 3 + 2] = z;
                spherePos[i * 3] = x;
                spherePos[i * 3 + 1] = y;
                spherePos[i * 3 + 2] = z;

                const pick = i % 12;
                const col = pick < 4 ? cCyan : (pick < 7 ? cElectric : (pick < 9 ? cBlue : (pick < 11 ? cTurq : cViolet)));
                sphereCol[i * 3] = col.r;
                sphereCol[i * 3 + 1] = col.g;
                sphereCol[i * 3 + 2] = col.b;

                if (i % 20 === 0 && circuitNodeIndices.length < 120) {{
                    circuitNodeIndices.push(i);
                }}
            }}

            const sphereGeo = new THREE.BufferGeometry();
            const posAttr = new THREE.BufferAttribute(spherePos, 3);
            posAttr.setUsage(THREE.DynamicDrawUsage);
            sphereGeo.setAttribute('position', posAttr);
            sphereGeo.setAttribute('color', new THREE.BufferAttribute(sphereCol, 3));
            const sphereMat = new THREE.PointsMaterial({{
                size: 0.082,
                map: particleTex,
                vertexColors: true,
                transparent: true,
                opacity: 0.90,
                depthWrite: false,
                blending: THREE.AdditiveBlending
            }});
            const spherePoints = new THREE.Points(sphereGeo, sphereMat);
            coreGroup.add(spherePoints);

            // 3) Connected Circuit-Like Neural Nodes & Line Segments
            const nodeCount = circuitNodeIndices.length;
            const nodePos = new Float32Array(nodeCount * 3);
            const lineCoords = [];
            for (let a = 0; a < nodeCount; a++) {{
                const idxA = circuitNodeIndices[a];
                const ax = sphereBasePos[idxA * 3];
                const ay = sphereBasePos[idxA * 3 + 1];
                const az = sphereBasePos[idxA * 3 + 2];
                nodePos[a * 3] = ax * 1.015;
                nodePos[a * 3 + 1] = ay * 1.015;
                nodePos[a * 3 + 2] = az * 1.015;

                let links = 0;
                for (let b = a + 1; b < nodeCount && links < 3; b++) {{
                    const idxB = circuitNodeIndices[b];
                    const dx = ax - sphereBasePos[idxB * 3];
                    const dy = ay - sphereBasePos[idxB * 3 + 1];
                    const dz = az - sphereBasePos[idxB * 3 + 2];
                    const distSq = dx * dx + dy * dy + dz * dz;
                    if (distSq < 1.32) {{
                        lineCoords.push(ax * 1.01, ay * 1.01, az * 1.01);
                        lineCoords.push(
                            sphereBasePos[idxB * 3] * 1.01,
                            sphereBasePos[idxB * 3 + 1] * 1.01,
                            sphereBasePos[idxB * 3 + 2] * 1.01
                        );
                        links++;
                    }}
                }}
            }}

            const nodeGeo = new THREE.BufferGeometry();
            nodeGeo.setAttribute('position', new THREE.BufferAttribute(nodePos, 3));
            const nodeMat = new THREE.PointsMaterial({{
                size: 0.145,
                color: 0x14f1d9,
                map: particleTex,
                transparent: true,
                opacity: 0.92,
                depthWrite: false,
                blending: THREE.AdditiveBlending
            }});
            const circuitNodes = new THREE.Points(nodeGeo, nodeMat);
            spherePoints.add(circuitNodes);

            const lineGeo = new THREE.BufferGeometry();
            lineGeo.setAttribute('position', new THREE.Float32BufferAttribute(lineCoords, 3));
            const lineMat = new THREE.LineBasicMaterial({{
                color: 0x00e5ff,
                transparent: true,
                opacity: 0.22,
                blending: THREE.AdditiveBlending
            }});
            const circuitLines = new THREE.LineSegments(lineGeo, lineMat);
            spherePoints.add(circuitLines);

            // Inner holographic geodesic frame
            const wireGeo = new THREE.IcosahedronGeometry(1.36, 2);
            const wireMat = new THREE.MeshBasicMaterial({{
                color: 0x38bdf8,
                wireframe: true,
                transparent: true,
                opacity: 0.11
            }});
            const wireMesh = new THREE.Mesh(wireGeo, wireMat);
            coreGroup.add(wireMesh);

            // 4) Three Orbital Particle Rings rotating at distinct speeds
            function createRing(radius, count, hexColor, tiltX, tiltZ) {{
                const pos = new Float32Array(count * 3);
                for (let i = 0; i < count; i++) {{
                    const a = (i / count) * Math.PI * 2;
                    const rJitter = radius + (Math.sin(i * 3.1) * 0.055);
                    pos[i * 3] = Math.cos(a) * rJitter;
                    pos[i * 3 + 1] = (Math.cos(i * 2.3) * 0.04);
                    pos[i * 3 + 2] = Math.sin(a) * rJitter;
                }}
                const geo = new THREE.BufferGeometry();
                geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
                const mat = new THREE.PointsMaterial({{
                    size: 0.078,
                    color: hexColor,
                    map: particleTex,
                    transparent: true,
                    opacity: 0.84,
                    depthWrite: false,
                    blending: THREE.AdditiveBlending
                }});
                const ring = new THREE.Points(geo, mat);
                ring.rotation.x = tiltX;
                ring.rotation.z = tiltZ;
                coreGroup.add(ring);
                return ring;
            }}

            const ring1 = createRing(2.54, 220, 0x00e5ff, 0.42, 0.18);
            const ring2 = createRing(2.92, 240, 0x14f1d9, -0.58, -0.35);
            const ring3 = createRing(3.30, 200, 0x3b82f6, 0.95, 0.45);

            // 5) Digital Scanning Waves (vertical sweep + radial pulse halo)
            const scanGeo = new THREE.TorusGeometry(2.08, 0.018, 12, 72);
            const scanMat = new THREE.MeshBasicMaterial({{
                color: 0x14f1d9,
                transparent: true,
                opacity: 0.45
            }});
            const scanRing = new THREE.Mesh(scanGeo, scanMat);
            scanRing.rotation.x = Math.PI / 2;
            coreGroup.add(scanRing);

            const pulseGeo = new THREE.RingGeometry(1.96, 2.02, 64);
            const pulseMat = new THREE.MeshBasicMaterial({{
                color: 0x00e5ff,
                side: THREE.DoubleSide,
                transparent: true,
                opacity: 0.25,
                blending: THREE.AdditiveBlending
            }});
            const pulseWave = new THREE.Mesh(pulseGeo, pulseMat);
            pulseWave.rotation.x = Math.PI * 0.36;
            coreGroup.add(pulseWave);

            // 6) Deep-space background starfield with scroll parallax
            const starCount = 380;
            const starPos = new Float32Array(starCount * 3);
            for (let i = 0; i < starCount; i++) {{
                starPos[i * 3] = (Math.random() - 0.5) * 26;
                starPos[i * 3 + 1] = (Math.random() - 0.5) * 18;
                starPos[i * 3 + 2] = -3 - Math.random() * 10;
            }}
            const starGeo = new THREE.BufferGeometry();
            starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
            const starMat = new THREE.PointsMaterial({{
                size: 0.068,
                color: 0x7dd3fc,
                map: particleTex,
                transparent: true,
                opacity: 0.52,
                depthWrite: false,
                blending: THREE.AdditiveBlending
            }});
            const starField = new THREE.Points(starGeo, starMat);
            scene.add(starField);

            // GSAP ScrollTrigger binding on the actual Streamlit scroller when available
            const scroller = getScrollContainer();
            if (gsap && ScrollTrigger && scroller) {{
                ScrollTrigger.defaults({{ scroller: scroller === pDoc.documentElement ? pWin : scroller }});
                ScrollTrigger.create({{
                    trigger: scroller.firstElementChild || pDoc.body,
                    start: 'top top',
                    end: 'bottom bottom',
                    scrub: 1.0,
                    onUpdate: (self) => {{
                        state.scrollProgress = self.progress;
                    }}
                }});
            }}

            function onResize() {{
                const w = pWin.innerWidth || 1280;
                const h = pWin.innerHeight || 720;
                camera.aspect = w / h;
                camera.updateProjectionMatrix();
                renderer.setSize(w, h, false);
            }}
            pWin.addEventListener('resize', onResize);

            let clockStart = performance.now();
            let particlesNeedReset = false;

            function animate(now) {{
                pWin.requestAnimationFrame(animate);
                if (pDoc.hidden) return;

                const t = (now - clockStart) * 0.001;
                const motionScale = reducedMotion ? 0.08 : 1.0;

                // Cursor activity decay: return smoothly to natural idle rotation when mouse stops
                const idleSec = state.lastPointerMoveMs ? (now - state.lastPointerMoveMs) * 0.001 : 99;
                const activeNow = state.pointerActive && idleSec < 1.15 && !reducedMotion;
                const decayFactor = activeNow ? 1.0 : Math.exp(-Math.max(0, idleSec - 1.15) * 1.15);

                const targetMX = state.mouseX * decayFactor;
                const targetMY = state.mouseY * decayFactor;
                state.smoothMouseX += (targetMX - state.smoothMouseX) * 0.045;
                state.smoothMouseY += (targetMY - state.smoothMouseY) * 0.045;

                const targetHover = activeNow ? 1.0 : 0.0;
                state.hoverEnergy += (targetHover - state.hoverEnergy) * 0.05;

                const targetScroll = state.scrollProgress;
                state.smoothScroll += (targetScroll - state.smoothScroll) * 0.07;

                const s = state.smoothScroll;
                const isMobile = (pWin.innerWidth || 1280) < 768;

                // Smooth scroll-linked sphere path: centered hero -> side choreography across sections
                let targetX = 0;
                let targetY = 0;
                let targetZ = 7.15;

                if (state.compact) {{
                    targetX = isMobile ? 0 : 2.35 - Math.sin(s * Math.PI) * 0.9;
                    targetY = 0.25 - s * 0.5;
                    targetZ = 8.4 - Math.sin(s * Math.PI) * 0.7;
                    coreGroup.scale.setScalar(isMobile ? 0.65 : 0.82);
                }} else {{
                    const waveX = Math.sin(s * Math.PI * 2.15) * (isMobile ? 0.45 : 2.45);
                    targetX = (s < 0.08 ? (isMobile ? 0 : 1.05 * (1 - s / 0.08)) : 0) + (s >= 0.08 ? waveX : 0);
                    targetY = Math.cos(s * Math.PI * 1.5) * 0.32;
                    targetZ = 7.05 - Math.sin(s * Math.PI) * 1.35 + Math.sin(s * Math.PI * 2) * 0.35;
                    coreGroup.scale.setScalar(isMobile ? 0.72 : 1.0);
                }}

                coreGroup.position.x += (targetX - coreGroup.position.x) * 0.08;
                coreGroup.position.y += (targetY - coreGroup.position.y) * 0.08;
                camera.position.z += (targetZ - camera.position.z) * 0.07;

                // Continuous idle rotation + smooth tilt toward cursor (eases back to 0 when stopped)
                const idleRotY = t * 0.16 * motionScale + s * Math.PI * 3.2;
                const idleRotX = Math.sin(t * 0.22) * 0.11 * motionScale + s * 1.05;
                spherePoints.rotation.y = idleRotY + state.smoothMouseX * 0.52;
                spherePoints.rotation.x = idleRotX - state.smoothMouseY * 0.38;

                // Subtle whole-core viewing-angle tilt toward pointer
                coreGroup.rotation.y += (state.smoothMouseX * 0.22 - coreGroup.rotation.y) * 0.05;
                coreGroup.rotation.x += (-state.smoothMouseY * 0.16 - coreGroup.rotation.x) * 0.05;

                wireMesh.rotation.y = -spherePoints.rotation.y * 0.62;
                wireMesh.rotation.x = spherePoints.rotation.x * 0.78;

                // Gentle hover glow on core, circuit links, and particle size/opacity
                const hEnergy = state.hoverEnergy;
                const pulseBeat = 0.5 + 0.5 * Math.sin(t * 2.1 * motionScale);
                innerCoreMat.opacity = 0.28 + 0.08 * pulseBeat + hEnergy * 0.22;
                innerCore.scale.setScalar(1.0 + 0.06 * pulseBeat + hEnergy * 0.12);
                coreHaloMat.opacity = 0.36 + 0.08 * pulseBeat + hEnergy * 0.28;
                coreHalo.scale.setScalar(3.3 + hEnergy * 0.65);
                lineMat.opacity = 0.19 + hEnergy * 0.18;
                sphereMat.size = 0.082 + hEnergy * 0.016;
                sphereMat.opacity = 0.88 + hEnergy * 0.10;
                corePointLight.intensity = 2.0 + hEnergy * 1.1;

                // Subtle surface particle ripple near pointer direction (only computed while active)
                if (hEnergy > 0.015 && !reducedMotion) {{
                    const pDirX = state.smoothMouseX * 1.4;
                    const pDirY = -state.smoothMouseY * 1.4;
                    const pDirZ = 1.4;
                    const len = Math.hypot(pDirX, pDirY, pDirZ) || 1;
                    const nx = pDirX / len, ny = pDirY / len, nz = pDirZ / len;
                    const rippleAmp = 0.085 * hEnergy;
                    for (let i = 0; i < sphereCount; i++) {{
                        const bx = sphereBasePos[i * 3];
                        const by = sphereBasePos[i * 3 + 1];
                        const bz = sphereBasePos[i * 3 + 2];
                        const dot = Math.max(0, (bx * nx + by * ny + bz * nz) * 0.5);
                        const wave = 1.0 + rippleAmp * dot * (0.7 + 0.3 * Math.sin(t * 4.2 + i * 0.09));
                        spherePos[i * 3] = bx * wave;
                        spherePos[i * 3 + 1] = by * wave;
                        spherePos[i * 3 + 2] = bz * wave;
                    }}
                    posAttr.needsUpdate = true;
                    particlesNeedReset = true;
                }} else if (particlesNeedReset) {{
                    spherePos.set(sphereBasePos);
                    posAttr.needsUpdate = true;
                    particlesNeedReset = false;
                }}

                // Rings rotate at distinct speeds & react subtly to scroll + cursor
                ring1.rotation.y = t * 0.34 * motionScale + s * 4.2 + state.smoothMouseX * 0.18;
                ring2.rotation.y = -t * 0.25 * motionScale - s * 3.1 - state.smoothMouseX * 0.14;
                ring3.rotation.y = t * 0.19 * motionScale + s * 2.4;
                ring3.rotation.x = 0.95 + Math.sin(s * Math.PI) * 0.32 + state.smoothMouseY * 0.15;

                // Digital scanning wave sweeping vertically along sphere
                const scanY = Math.sin(t * 1.35 * motionScale + s * 4.0) * 1.78;
                scanRing.position.y = scanY;
                const radiusFactor = Math.max(0.25, Math.sqrt(Math.max(0.08, 1 - Math.pow(scanY / 2.08, 2))));
                scanRing.scale.set(radiusFactor, radiusFactor, 1);
                scanMat.opacity = reducedMotion ? 0.18 : (0.22 + 0.30 * radiusFactor + hEnergy * 0.15);

                // Expanding subtle radial pulse ring
                const wavePhase = (t * 0.45 * motionScale) % 1;
                pulseWave.scale.setScalar(1.0 + wavePhase * 0.48);
                pulseMat.opacity = (1.0 - wavePhase) * (0.22 + hEnergy * 0.18);

                // Background starfield parallax
                starField.position.y = s * 2.6;
                starField.rotation.y = state.smoothMouseX * 0.08 + s * 0.35;

                renderer.render(scene, camera);
            }}

            pWin.requestAnimationFrame(animate);
            return true;
        }}

        // Offline / Fallback 3D-projected Canvas2D Particle Sphere if CDN Three.js is unreachable
        function startCanvas2DFallback() {{
            const ctx = canvas.getContext('2d');
            if (!ctx) return;

            const pts = [];
            for (let i = 0; i < 480; i++) {{
                const phi = Math.acos(1 - 2 * (i + 0.5) / 480);
                const theta = Math.PI * (1 + Math.sqrt(5)) * i;
                pts.push({{
                    x: Math.sin(phi) * Math.cos(theta),
                    y: Math.cos(phi),
                    z: Math.sin(phi) * Math.sin(theta),
                    col: i % 3 === 0 ? '#00E5FF' : (i % 3 === 1 ? '#14F1D9' : '#3B82F6')
                }});
            }}

            function resize2d() {{
                const dpr = Math.min(pWin.devicePixelRatio || 1, 1.5);
                canvas.width = (pWin.innerWidth || 1280) * dpr;
                canvas.height = (pWin.innerHeight || 720) * dpr;
                ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            }}
            resize2d();
            pWin.addEventListener('resize', resize2d);

            function draw(now) {{
                pWin.requestAnimationFrame(draw);
                if (pDoc.hidden) return;
                const w = pWin.innerWidth || 1280;
                const h = pWin.innerHeight || 720;
                ctx.clearRect(0, 0, w, h);

                const idleSec = state.lastPointerMoveMs ? (now - state.lastPointerMoveMs) * 0.001 : 99;
                const activeNow = state.pointerActive && idleSec < 1.15 && !reducedMotion;
                const decay = activeNow ? 1.0 : Math.exp(-Math.max(0, idleSec - 1.15) * 1.15);
                state.smoothMouseX += (state.mouseX * decay - state.smoothMouseX) * 0.05;
                state.smoothMouseY += (state.mouseY * decay - state.smoothMouseY) * 0.05;
                state.hoverEnergy += ((activeNow ? 1.0 : 0.0) - state.hoverEnergy) * 0.05;
                state.smoothScroll += (state.scrollProgress - state.smoothScroll) * 0.08;

                const s = state.smoothScroll;
                const t = now * 0.001 * (reducedMotion ? 0.08 : 1.0);
                const cx = w * (0.52 + Math.sin(s * Math.PI * 2) * 0.24);
                const cy = h * 0.48;
                const radius = Math.min(w, h) * (0.24 + Math.sin(s * Math.PI) * 0.04);

                // Central core glow
                const coreGrad = ctx.createRadialGradient(cx, cy, 4, cx, cy, radius * 0.55);
                coreGrad.addColorStop(0, 'rgba(0, 229, 255, ' + (0.28 + state.hoverEnergy * 0.22) + ')');
                coreGrad.addColorStop(1, 'rgba(0, 229, 255, 0)');
                ctx.fillStyle = coreGrad;
                ctx.beginPath();
                ctx.arc(cx, cy, radius * 0.55, 0, Math.PI * 2);
                ctx.fill();

                const rotY = t * 0.4 + s * Math.PI * 3.2 + state.smoothMouseX * 0.5;
                const rotX = 0.35 + s * 0.9 - state.smoothMouseY * 0.35;
                const cosY = Math.cos(rotY), sinY = Math.sin(rotY);
                const cosX = Math.cos(rotX), sinX = Math.sin(rotX);

                for (let i = 0; i < pts.length; i++) {{
                    const p = pts[i];
                    const x1 = p.x * cosY - p.z * sinY;
                    const z1 = p.x * sinY + p.z * cosY;
                    const y2 = p.y * cosX - z1 * sinX;
                    const z2 = p.y * sinX + z1 * cosX;
                    const depth = (z2 + 1.5) / 2.5;
                    ctx.globalAlpha = Math.max(0.16, Math.min(0.95, depth + state.hoverEnergy * 0.12));
                    ctx.fillStyle = p.col;
                    ctx.beginPath();
                    ctx.arc(cx + x1 * radius, cy + y2 * radius, 1.5 + depth * 1.8, 0, Math.PI * 2);
                    ctx.fill();
                }}
                ctx.globalAlpha = 1;
            }}
            pWin.requestAnimationFrame(draw);
        }}

        attachScrollListener();
        setTimeout(refreshScrollObservers, 100);
        setTimeout(refreshScrollObservers, 500);

        Promise.all([
            loadScript('https://cdnjs.cloudflare.com/ajax/libs/three.js/r134/three.min.js'),
            loadScript('https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js'),
            loadScript('https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/ScrollTrigger.min.js')
        ]).then(() => {{
            if (!startThreeEngine()) {{
                startCanvas2DFallback();
            }}
        }}).catch(() => {{
            startCanvas2DFallback();
        }});
    }})();
    </script>
    </body>
    </html>
    """
    if hasattr(st, "iframe"):
        st.iframe(html, height=1)
    else:
        components.html(html, height=0, scrolling=False)
