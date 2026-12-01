/**
 * Shared, mutable state for the project world. <ScrollEngine/> writes it every frame and the
 * R3F scene reads it in useFrame, so the camera follows the page without React re-renders.
 */
export const world = {
  /**
   * Camera position along the stations: 0 = first project, 1 = second, … Between whole
   * numbers the camera is flying; it rests on each station for a stretch of scroll first.
   */
  u: 0,
  /** Number of stations, set by the scene. */
  count: 0,
};

/** Fraction of each station-to-station step spent resting before the camera flies on. */
export const DWELL = 0.32;

/** Scroll progress (0 → 1 across the world) to camera position along the stations. */
export function stationAt(p: number, count: number) {
  if (count < 2) return 0;
  const s = p * (count - 1);
  const i = Math.min(count - 2, Math.floor(s));
  const f = s - i;
  const t = Math.min(1, Math.max(0, (f - DWELL) / (1 - 2 * DWELL)));
  return i + t * t * (3 - 2 * t);
}
