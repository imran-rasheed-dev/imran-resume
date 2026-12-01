import * as THREE from "three";

/**
 * Live canvas textures for the SCREEN_* meshes exported from Blender. Each is painted once;
 * the code screen gets a blinking caret by repainting a small area.
 */
type Painter = (g: CanvasRenderingContext2D, w: number, h: number) => void;

const MONO = "500 26px 'Geist Mono', ui-monospace, monospace";

const code: Painter = (g, w, h) => {
  g.fillStyle = "#0d1017";
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#151a24";
  g.fillRect(0, 0, w, 38);
  ["#ff5f57", "#febc2e", "#28c840"].forEach((c, i) => {
    g.fillStyle = c;
    g.beginPath();
    g.arc(26 + i * 24, 19, 7, 0, Math.PI * 2);
    g.fill();
  });
  const lines: [string, string][][] = [
    [["#c792ea", "export default "], ["#82aaff", "function "], ["#ffcb6b", "Portfolio"], ["#e6e6e6", "() {"]],
    [["#c792ea", "  const "], ["#e6e6e6", "dev = "], ["#c3e88d", '"Imran Rasheed"'], ["#e6e6e6", ";"]],
    [["#c792ea", "  const "], ["#e6e6e6", "role = "], ["#c3e88d", '"Full Stack"'], ["#e6e6e6", ";"]],
    [["#c792ea", "  const "], ["#e6e6e6", "stack = ["], ["#c3e88d", '"Next.js"'], ["#e6e6e6", ", "], ["#c3e88d", '"Node"'], ["#e6e6e6", "];"]],
    [["#e6e6e6", ""]],
    [["#c792ea", "  return "], ["#89ddff", "<"], ["#ff6a3d", "Products "], ["#ffcb6b", "shipped"], ["#89ddff", "={"], ["#f78c6c", "7"], ["#89ddff", "} />"]],
    [["#e6e6e6", "}"]],
  ];
  g.font = MONO;
  g.textBaseline = "middle";
  lines.forEach((parts, i) => {
    let x = 34;
    g.fillStyle = "#4b5263";
    g.fillText(String(i + 1), 8, 70 + i * 40);
    parts.forEach(([c, t]) => {
      g.fillStyle = c;
      g.fillText(t, x + 14, 70 + i * 40);
      x += g.measureText(t).width;
    });
  });
};

const about: Painter = (g, w, h) => {
  const grad = g.createLinearGradient(0, 0, w, h);
  grad.addColorStop(0, "#1b1f2c");
  grad.addColorStop(1, "#2b1a17");
  g.fillStyle = grad;
  g.fillRect(0, 0, w, h);
  g.fillStyle = "#ff6a3d";
  g.font = "800 64px 'Bricolage Grotesque', sans-serif";
  g.fillText("Imran.", 40, 110);
  g.fillStyle = "#f3f1ea";
  g.font = "500 30px 'Geist', sans-serif";
  g.fillText("Full Stack Developer", 40, 165);
  g.fillStyle = "#8a8f99";
  g.font = MONO;
  ["Next.js · React · Node.js", "5+ years · 7+ products"].forEach((t, i) => g.fillText(t, 40, 230 + i * 40));
};

const terminal: Painter = (g, w, h) => {
  g.fillStyle = "#0a0c10";
  g.fillRect(0, 0, w, h);
  g.font = MONO;
  const lines: [string, string][] = [
    ["#ff6a3d", "❯ npm run apply"],
    ["#8a8f99", "[1/8] Loading profile..."],
    ["#8a8f99", "[3/8] Collecting jobs..."],
    ["#8a8f99", "[6/8] Writing emails..."],
    ["#6ee7a8", "✓ 184 jobs collected"],
    ["#6ee7a8", "✓ 62 relevant · 21 sent"],
    ["#f3f1ea", "Report: batch-001.pdf"],
  ];
  lines.forEach(([c, t], i) => {
    g.fillStyle = c;
    g.fillText(t, 26, 46 + i * 40);
  });
};

const skills: Painter = (g, w, h) => {
  g.fillStyle = "#11141b";
  g.fillRect(0, 0, w, h);
  const chips = ["Next.js", "React", "TypeScript", "Node.js", "NestJS", "Prisma", "PostgreSQL", "MongoDB", "Redis", "Claude"];
  g.font = "600 24px 'Geist', sans-serif";
  let x = 24;
  let y = 40;
  chips.forEach((c) => {
    const tw = g.measureText(c).width + 30;
    if (x + tw > w - 20) {
      x = 24;
      y += 52;
    }
    g.fillStyle = "#1f2430";
    g.beginPath();
    g.roundRect(x, y, tw, 38, 19);
    g.fill();
    g.fillStyle = "#f3f1ea";
    g.fillText(c, x + 15, y + 26);
    x += tw + 10;
  });
};

const PAINTERS: Record<string, [Painter, number, number]> = {
  code: [code, 640, 370],
  about: [about, 640, 400],
  terminal: [terminal, 640, 400],
  skills: [skills, 512, 330],
};

export function screenTexture(key: string) {
  const entry = PAINTERS[key];
  if (!entry) return null;
  const [paint, w, h] = entry;
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d");
  if (!g) return null;
  paint(g, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}
