/**
 * The stations of the 3D tour, in scroll order. Each id matches the nodes exported by
 * blender/build_world.py (station_<id>, cam_<id>, look_<id>, bot_<id>).
 */
export const STATIONS = [
  { id: "hero", anchor: "top", label: "Intro" },
  { id: "about", anchor: "about", label: "About" },
  { id: "experience", anchor: "experience", label: "Experience" },
  { id: "youhook", anchor: "work", label: "YouHook", project: "youhook" },
  { id: "shopfaymont", label: "Shopfaymont", project: "shopfaymont" },
  { id: "roadster", label: "Roadster", project: "roadster" },
  { id: "nightedition", label: "Night Edition", project: "night-edition" },
  { id: "jobapply", label: "Job Apply Batch", project: "job-apply-batch" },
  { id: "seekho", label: "Seekho Khelo", project: "seekho-khelo" },
  { id: "jollypops", label: "Jolly Pops", project: "jolly-pops" },
  { id: "playlounge", label: "Play Lounge", project: "playlounge" },
  { id: "hoyhoy", label: "Hoy Hoy Ibiza", project: "hoyhoy" },
  { id: "skills", anchor: "stack", label: "Toolkit" },
  { id: "contact", anchor: "contact", label: "Contact" },
] as const;

export type StationId = (typeof STATIONS)[number]["id"];

/** Which side of the screen a station's card sits on (the island sits on the other). */
export const cardSide = (i: number) => (i % 2 === 0 ? "left" : "right");
