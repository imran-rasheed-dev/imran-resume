"use client";

import dynamic from "next/dynamic";
import { Children, Component, useCallback, useState, type ReactNode } from "react";
import { STATIONS, cardSide } from "@/lib/tour";

const TourScene = dynamic(() => import("./TourScene"), { ssr: false });

class WebGLBoundary extends Component<{ onFail: () => void; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch() {
    this.props.onFail();
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

/**
 * The whole page as a flight through a 3D world. One sticky full-screen stage holds the canvas
 * and every section's card; <ScrollEngine/> turns scroll into the camera position (world.u) and
 * each card's visibility (--v). Cards are ordinary server-rendered content, so text, links and
 * SEO don't depend on WebGL.
 *
 * Without WebGL, or with reduced motion, the stage turns into a plain stacked page ("flat").
 */
export default function Tour({ children }: { children: ReactNode }) {
  const cards = Children.toArray(children);
  const [failed, setFailed] = useState(false);
  const [ready, setReady] = useState(false);
  const onReady = useCallback(() => setReady(true), []);

  return (
    <div
      data-world
      data-flat={failed ? "true" : undefined}
      className="tour relative"
      style={{ ["--stations" as string]: STATIONS.length }}
    >
      <div className="tour-stage">
        {!failed && (
          <div className={`tour-canvas absolute inset-0 transition-opacity duration-1000 ${ready ? "opacity-100" : "opacity-0"}`}>
            <WebGLBoundary onFail={() => setFailed(true)}>
              <TourScene onReady={onReady} />
            </WebGLBoundary>
          </div>
        )}
        {!ready && !failed && (
          <div aria-hidden className="tour-loader pointer-events-none absolute inset-0 grid place-items-center">
            <div className="flex flex-col items-center gap-4 font-mono text-[10px] uppercase tracking-[0.25em] text-bone-faint">
              <span className="h-10 w-10 animate-spin rounded-full border-2 border-white/10 border-t-ember" />
              Building the world
            </div>
          </div>
        )}
        <div aria-hidden className="tour-vignette pointer-events-none absolute inset-0" />

        {cards.map((card, i) => (
          <section
            key={STATIONS[i]?.id ?? i}
            id={"anchor" in (STATIONS[i] ?? {}) ? (STATIONS[i] as { anchor: string }).anchor : undefined}
            data-world-card={i}
            data-side={cardSide(i)}
            aria-label={STATIONS[i]?.label}
            className="world-card"
          >
            {card}
          </section>
        ))}

        {/* station rail */}
        <nav aria-label="Sections" className="tour-rail absolute right-3 top-1/2 z-20 hidden -translate-y-1/2 md:block lg:right-5">
          <ol className="flex flex-col items-end gap-2">
            {STATIONS.map((s, i) => (
              <li key={s.id}>
                <a href={`#station-${i}`} data-world-dot={i} className="world-dot group flex items-center gap-3 py-0.5 font-mono text-[10px] uppercase tracking-[0.18em]">
                  <span className="world-dot-label text-bone-faint transition-colors group-hover:text-bone">{s.label}</span>
                  <span className="world-dot-mark h-1.5 w-1.5 rounded-full bg-bone-faint transition-all" />
                </a>
              </li>
            ))}
          </ol>
        </nav>

        <div aria-hidden className="tour-progress-track pointer-events-none absolute inset-x-0 bottom-0 z-20 h-[2px] bg-white/5">
          <div className="world-progress h-full origin-left bg-ember" />
        </div>
      </div>
    </div>
  );
}
