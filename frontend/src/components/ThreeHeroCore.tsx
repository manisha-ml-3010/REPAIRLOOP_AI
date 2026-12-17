import { useEffect, useRef, type MutableRefObject } from 'react';
import * as THREE from 'three';

interface ThreeHeroCoreProps {
  progressRef: MutableRefObject<number>;
}

export function ThreeHeroCore({ progressRef }: ThreeHeroCoreProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(
      42,
      container.clientWidth / Math.max(1, container.clientHeight),
      0.1,
      100
    );
    camera.position.set(1.1, 0.1, 5.4);

    const renderer = new THREE.WebGLRenderer({
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(container.clientWidth, container.clientHeight);
    container.appendChild(renderer.domElement);

    const group = new THREE.Group();
    group.position.set(0.85, 0, 0);
    scene.add(group);

    // Emerald holographic ring (#15966F)
    const ringGeo1 = new THREE.TorusGeometry(1.9, 0.012, 16, 120);
    const ringMat1 = new THREE.MeshBasicMaterial({
      color: 0x15966f,
      transparent: true,
      opacity: 0.48,
    });
    const ring1 = new THREE.Mesh(ringGeo1, ringMat1);
    ring1.rotation.x = Math.PI * 0.36;
    group.add(ring1);

    // Champagne-copper orbital ring (#C99370)
    const ringGeo2 = new THREE.TorusGeometry(2.35, 0.009, 16, 128);
    const ringMat2 = new THREE.MeshBasicMaterial({
      color: 0xc99370,
      transparent: true,
      opacity: 0.42,
    });
    const ring2 = new THREE.Mesh(ringGeo2, ringMat2);
    ring2.rotation.y = Math.PI * 0.28;
    ring2.rotation.x = -Math.PI * 0.22;
    group.add(ring2);

    // Fine geometric diagnostic wireframe core
    const coreGeo = new THREE.IcosahedronGeometry(0.62, 1);
    const coreWire = new THREE.WireframeGeometry(coreGeo);
    const coreMat = new THREE.LineBasicMaterial({
      color: 0xa1b6a5,
      transparent: true,
      opacity: 0.28,
    });
    const coreMesh = new THREE.LineSegments(coreWire, coreMat);
    group.add(coreMesh);

    // Technical telemetry particles
    const particleCount = 44;
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i++) {
      const angle = (i / particleCount) * Math.PI * 2;
      const radius = 1.7 + (i % 3) * 0.42;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = ((i % 5) - 2) * 0.42;
      positions[i * 3 + 2] = Math.sin(angle) * radius;
    }
    const particleGeo = new THREE.BufferGeometry();
    particleGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const particleMat = new THREE.PointsMaterial({
      color: 0xf5f2e9,
      size: 0.038,
      transparent: true,
      opacity: 0.52,
    });
    const particles = new THREE.Points(particleGeo, particleMat);
    group.add(particles);

    let pointerX = 0;
    let pointerY = 0;
    const onPointerMove = (e: PointerEvent) => {
      const rect = container.getBoundingClientRect();
      pointerX = ((e.clientX - rect.left) / Math.max(1, rect.width) - 0.5) * 0.35;
      pointerY = ((e.clientY - rect.top) / Math.max(1, rect.height) - 0.5) * 0.35;
    };
    window.addEventListener('pointermove', onPointerMove, { passive: true });

    const onResize = () => {
      if (!container) return;
      camera.aspect = container.clientWidth / Math.max(1, container.clientHeight);
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
      group.position.x = container.clientWidth < 768 ? 0 : 0.85;
    };
    onResize();
    window.addEventListener('resize', onResize);

    let rafId = 0;
    const clock = new THREE.Clock();

    const animate = () => {
      rafId = requestAnimationFrame(animate);
      const elapsed = clock.getElapsedTime();
      const scrollRot = progressRef.current * Math.PI * 1.5;

      if (!prefersReducedMotion) {
        ring1.rotation.z = elapsed * 0.14 + scrollRot * 0.45;
        ring2.rotation.z = -elapsed * 0.11 - scrollRot * 0.32;
        coreMesh.rotation.y = elapsed * 0.2 + scrollRot * 0.8;
        coreMesh.rotation.x = Math.sin(elapsed * 0.35) * 0.18;
        particles.rotation.y = elapsed * 0.06 + scrollRot * 0.22;
        group.rotation.y += (pointerX - group.rotation.y) * 0.04;
        group.rotation.x += (pointerY - group.rotation.x) * 0.04;
      }

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('resize', onResize);
      ringGeo1.dispose();
      ringMat1.dispose();
      ringGeo2.dispose();
      ringMat2.dispose();
      coreGeo.dispose();
      coreWire.dispose();
      coreMat.dispose();
      particleGeo.dispose();
      particleMat.dispose();
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [progressRef]);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 z-10 opacity-75 mix-blend-screen"
    />
  );
}
