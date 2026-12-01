"use client";

import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { DRACOLoader } from "three/examples/jsm/loaders/DRACOLoader.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { EffectComposer } from "three/examples/jsm/postprocessing/EffectComposer.js";
import { OutputPass } from "three/examples/jsm/postprocessing/OutputPass.js";
import { RenderPass } from "three/examples/jsm/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";
import { STATIONS, cardSide } from "@/lib/tour";
import { world } from "@/lib/world-store";
import { screenTexture } from "./screens";

const WORLD_URL = "/models/world.glb";
const ROBOT_URL = "/models/robot.glb";

let draco: DRACOLoader | null = null;
function withDraco(loader: GLTFLoader) {
  if (!draco) {
    draco = new DRACOLoader();
    draco.setDecoderPath("/draco/");
    draco.setDecoderConfig({ type: "wasm" });
  }
  loader.setDRACOLoader(draco);
}

/** Small seeded PRNG so procedural extras are identical on every render. */
function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

type Anchors = {
  cam: THREE.CatmullRomCurve3;
  look: THREE.CatmullRomCurve3;
  bot: THREE.CatmullRomCurve3;
  islands: { pos: THREE.Vector3; r: number }[];
};

/* ───────────── environment ───────────── */

function Environment() {
  const get = useThree((s) => s.get);
  useEffect(() => {
    const { gl, scene } = get();
    const pmrem = new THREE.PMREMGenerator(gl);
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = env;
    scene.environmentIntensity = 0.28;
    scene.fog = new THREE.Fog("#0d1230", 45, 170);
    return () => {
      scene.environment = null;
      scene.fog = null;
      env.dispose();
      pmrem.dispose();
    };
  }, [get]);
  return null;
}

function Sky({ mobile }: { mobile: boolean }) {
  const group = useRef<THREE.Group>(null);
  const stars = useMemo(() => {
    const n = mobile ? 900 : 2400;
    const rand = rng(7);
    const pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const u = rand() * 1.8 - 0.8;
      const a = rand() * Math.PI * 2;
      const r = 260 + rand() * 40;
      const s = Math.sqrt(1 - u * u);
      pos.set([Math.cos(a) * s * r, u * r, Math.sin(a) * s * r], i * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    return g;
  }, [mobile]);
  const dome = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        vertexShader: "varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
        fragmentShader:
          "varying vec3 vP; void main(){ float h = vP.y; vec3 top = vec3(0.012,0.016,0.055); vec3 mid = vec3(0.03,0.038,0.11); vec3 low = vec3(0.11,0.06,0.12); vec3 c = mix(low, mid, smoothstep(-0.25,0.12,h)); c = mix(c, top, smoothstep(0.12,0.75,h)); gl_FragColor = vec4(c,1.0); }",
      }),
    []
  );
  useEffect(
    () => () => {
      stars.dispose();
      dome.dispose();
    },
    [stars, dome]
  );
  useFrame(({ camera }) => group.current?.position.copy(camera.position));
  return (
    <group ref={group}>
      <mesh material={dome} renderOrder={-2}>
        <sphereGeometry args={[320, 32, 16]} />
      </mesh>
      <points geometry={stars} renderOrder={-1}>
        <pointsMaterial size={mobile ? 1.6 : 1.3} color="#dfe6ff" sizeAttenuation fog={false} transparent opacity={0.85} depthWrite={false} />
      </points>
    </group>
  );
}

/** Instanced grass blades on every island top, swaying in a shader. */
function Grass({ islands, mobile }: { islands: Anchors["islands"]; mobile: boolean }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const per = mobile ? 260 : 700;
  const count = islands.length * per;
  const uTime = useRef({ value: 0 });
  const { geo, material } = useMemo(() => {
    const g = new THREE.ConeGeometry(0.035, 0.34, 3, 1);
    g.translate(0, 0.17, 0);
    const m = new THREE.MeshStandardMaterial({ color: "#ffffff", roughness: 0.9 });
    m.onBeforeCompile = (shader) => {
      shader.uniforms.uTime = uTime.current;
      shader.vertexShader = "uniform float uTime;\n" + shader.vertexShader.replace(
        "#include <begin_vertex>",
        `#include <begin_vertex>
         vec4 wp = instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0);
         float sway = sin(uTime * 1.6 + wp.x * 0.7 + wp.z * 0.5) * 0.08 * position.y / 0.34;
         transformed.x += sway; transformed.z += sway * 0.6;`
      );
    };
    return { geo: g, material: m };
  }, []);
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    const rand = rng(3);
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const s = new THREE.Vector3();
    const p = new THREE.Vector3();
    const c = new THREE.Color();
    const greens = ["#7cc46b", "#69b65c", "#8fd27a", "#5aa652"].map((h) => new THREE.Color(h));
    let k = 0;
    islands.forEach((isl) => {
      for (let j = 0; j < per; j++) {
        const a = rand() * Math.PI * 2;
        const rr = Math.sqrt(rand()) * isl.r * 0.92;
        p.set(isl.pos.x + Math.cos(a) * rr, isl.pos.y + 0.02 + (1 - rr / isl.r) * 0.1, isl.pos.z + Math.sin(a) * rr);
        q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rand() * Math.PI);
        const h = 0.6 + rand() * 0.9;
        s.set(1, h, 1);
        m.compose(p, q, s);
        mesh.setMatrixAt(k, m);
        c.copy(greens[Math.floor(rand() * greens.length)]);
        mesh.setColorAt(k, c);
        k++;
      }
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.computeBoundingSphere();
  }, [islands, per]);
  useEffect(
    () => () => {
      geo.dispose();
      material.dispose();
    },
    [geo, material]
  );
  useFrame((state) => {
    uTime.current.value = state.clock.elapsedTime;
  });
  return <instancedMesh ref={ref} args={[geo, material, count]} receiveShadow={!mobile} frustumCulled={false} />;
}

/** Fireflies drifting around the islands, additive points. */
function Fireflies({ islands, mobile }: { islands: Anchors["islands"]; mobile: boolean }) {
  const ref = useRef<THREE.Points>(null);
  const { geo, base } = useMemo(() => {
    const per = mobile ? 10 : 22;
    const rand = rng(9);
    const pts: number[] = [];
    islands.forEach((isl) => {
      for (let j = 0; j < per; j++) {
        const a = rand() * Math.PI * 2;
        const rr = rand() * isl.r * 1.3;
        pts.push(isl.pos.x + Math.cos(a) * rr, isl.pos.y + 0.6 + rand() * 3.5, isl.pos.z + Math.sin(a) * rr);
      }
    });
    const arr = new Float32Array(pts);
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(arr.slice(), 3));
    return { geo: g, base: arr };
  }, [islands, mobile]);
  useEffect(() => () => geo.dispose(), [geo]);
  useFrame((state) => {
    const t = state.clock.elapsedTime;
    const attr = geo.getAttribute("position") as THREE.BufferAttribute;
    for (let i = 0; i < attr.count; i++) {
      attr.setXYZ(i, base[i * 3] + Math.sin(t * 0.6 + i) * 0.35, base[i * 3 + 1] + Math.sin(t * 0.9 + i * 1.7) * 0.25, base[i * 3 + 2] + Math.cos(t * 0.5 + i) * 0.35);
    }
    attr.needsUpdate = true;
  });
  return (
    <points ref={ref} geometry={geo}>
      <pointsMaterial size={0.14} color={[2.4, 1.6, 0.7]} toneMapped={false} transparent opacity={0.9} depthWrite={false} blending={THREE.AdditiveBlending} />
    </points>
  );
}

/* ───────────── the world (Blender) ───────────── */

function World({ onAnchors, mobile }: { onAnchors: (a: Anchors) => void; mobile: boolean }) {
  const gltf = useLoader(GLTFLoader, WORLD_URL, withDraco);
  const mixer = useMemo(() => new THREE.AnimationMixer(gltf.scene), [gltf]);

  useEffect(() => {
    const scene = gltf.scene;
    scene.updateMatrixWorld(true);
    const textures: THREE.Texture[] = [];
    scene.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = !mobile;
      mesh.receiveShadow = !mobile;
      if (mesh.name.startsWith("SCREEN_")) {
        const tex = screenTexture(mesh.name.slice(7).split(".")[0].replace(/_\d+$/, ""));
        if (tex) {
          tex.flipY = false;
          textures.push(tex);
          mesh.material = new THREE.MeshBasicMaterial({ map: tex, toneMapped: false });
        }
      }
    });
    // camera, look and robot anchors along the tour
    const v = (name: string) => {
      const n = scene.getObjectByName(name);
      return n ? n.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3();
    };
    const cams = STATIONS.map((s) => v(`cam_${s.id}`));
    const looks = STATIONS.map((s) => v(`look_${s.id}`));
    const bots = STATIONS.map((s) => v(`bot_${s.id}`));
    const islands = STATIONS.map((s) => {
      const n = scene.getObjectByName(`station_${s.id}`);
      return { pos: n ? n.getWorldPosition(new THREE.Vector3()) : new THREE.Vector3(), r: Number(n?.userData.radius ?? 5) };
    });
    onAnchors({
      cam: new THREE.CatmullRomCurve3(cams, false, "centripetal"),
      look: new THREE.CatmullRomCurve3(looks, false, "centripetal"),
      bot: new THREE.CatmullRomCurve3(bots, false, "centripetal"),
      islands,
    });
    // Blender exports one looping clip per animated object: play them all
    gltf.animations.forEach((clip) => mixer.clipAction(clip).play());
    return () => {
      mixer.stopAllAction();
      textures.forEach((t) => t.dispose());
    };
  }, [gltf, mixer, onAnchors, mobile]);

  useFrame((_, dt) => mixer.update(Math.min(dt, 0.1)));
  return <primitive object={gltf.scene} />;
}

/* ───────────── the guide robot ───────────── */

const tmpA = new THREE.Vector3();
const tmpB = new THREE.Vector3();
const tmpC = new THREE.Vector3();

function Robot({ anchors, count, mobile }: { anchors: Anchors; count: number; mobile: boolean }) {
  const gltf = useLoader(GLTFLoader, ROBOT_URL, withDraco);
  const holder = useRef<THREE.Group>(null);
  const mixer = useMemo(() => new THREE.AnimationMixer(gltf.scene), [gltf]);
  useEffect(() => {
    gltf.scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) m.castShadow = !mobile;
    });
    gltf.animations.forEach((clip) => mixer.clipAction(clip).play());
    return () => {
      mixer.stopAllAction();
    };
  }, [gltf, mixer, mobile]);
  const yaw = useRef(0);
  useFrame((state, dt) => {
    mixer.update(Math.min(dt, 0.1));
    const g = holder.current;
    if (!g) return;
    const u = Math.min(count - 1, Math.max(0, world.u));
    const t = count > 1 ? u / (count - 1) : 0;
    const f = u - Math.floor(u);
    const fly = Math.sin(f * Math.PI);
    anchors.bot.getPoint(t, tmpA);
    // narrow portrait screens: pull the robot in toward the island centre so it stays in frame
    if (state.size.width < state.size.height * 0.95) {
      anchors.look.getPoint(t, tmpC);
      tmpA.x += (tmpC.x - tmpA.x) * 0.45;
    }
    // while travelling the robot rises and flies just ahead of the camera
    tmpA.y += fly * 2.2;
    g.position.lerp(tmpA, 1 - Math.exp(-dt * 6));
    // face the camera at rest, face the direction of travel in flight
    anchors.bot.getPoint(Math.min(1, t + 0.01), tmpB);
    tmpC.copy(state.camera.position).sub(g.position);
    const toCam = Math.atan2(tmpC.x, tmpC.z);
    tmpB.sub(tmpA);
    const toTravel = Math.atan2(tmpB.x, tmpB.z);
    const target = toCam + (toTravel - toCam) * fly * 0.6;
    let d = target - yaw.current;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    yaw.current += d * (1 - Math.exp(-dt * 5));
    g.rotation.set(fly * 0.25, yaw.current, 0);
  });
  return (
    <group ref={holder} scale={mobile ? 1.15 : 1}>
      {/* the Blender robot faces +Y there, which is -Z here: turn it to face +Z */}
      <primitive object={gltf.scene} rotation-y={Math.PI} />
    </group>
  );
}

/* ───────────── camera + key light ───────────── */

function Rig({ anchors, count, shadows }: { anchors: Anchors; count: number; shadows: boolean }) {
  const get = useThree((s) => s.get);
  const light = useRef<THREE.DirectionalLight>(null);
  const shift = useRef({ x: 0, y: 0 });
  useFrame((state) => {
    const cam = state.camera as THREE.PerspectiveCamera;
    const size = state.size;
    const u = Math.min(count - 1, Math.max(0, world.u));
    const t = count > 1 ? u / (count - 1) : 0;
    const f = u - Math.floor(u);
    const fly = Math.sin(f * Math.PI);
    anchors.cam.getPoint(t, tmpA);
    anchors.look.getPoint(t, tmpB);

    const portrait = size.width < size.height * 0.95;
    const aspect = size.width / size.height;
    const back = portrait ? Math.min(2.4, Math.max(1.55, 0.95 / aspect)) : size.width < 1024 ? 1.4 : 1.28;
    tmpA.sub(tmpB).multiplyScalar(back + fly * 0.3).add(tmpB);
    tmpA.y += fly * 4.5; // a hop over the gap between islands
    cam.position.copy(tmpA);
    cam.lookAt(tmpB);

    // push the island to the side opposite its card (desktop) or above the card (portrait)
    const side = (i: number) => (cardSide(i) === "left" ? 1 : -1);
    const i0 = Math.floor(u);
    const s0 = side(i0);
    const s1 = side(Math.min(count - 1, i0 + 1));
    const e = f * f * (3 - 2 * f);
    const tx = portrait ? 0 : (s0 + (s1 - s0) * e) * 0.2;
    // portrait: islands sit above their card, except the intro, whose text is at the top
    const tyAt = (i: number) => (portrait ? (i === 0 ? -0.2 : 0.18) : 0);
    const ty = tyAt(i0) + (tyAt(Math.min(count - 1, i0 + 1)) - tyAt(i0)) * e;
    shift.current.x += (tx - shift.current.x) * 0.2;
    shift.current.y += (ty - shift.current.y) * 0.2;
    cam.setViewOffset(size.width, size.height, -shift.current.x * size.width, shift.current.y * size.height, size.width, size.height);

    // the key light (and its shadow camera) follows the station in view
    const l = light.current;
    if (l) {
      l.position.set(tmpB.x + 10, tmpB.y + 16, tmpB.z - 4);
      l.target.position.copy(tmpB);
      l.target.updateMatrixWorld();
    }
  });
  useEffect(() => () => (get().camera as THREE.PerspectiveCamera).clearViewOffset(), [get]);
  return (
    <directionalLight
      ref={light}
      intensity={1.9}
      color="#ffe2c4"
      castShadow={shadows}
      shadow-mapSize-width={2048}
      shadow-mapSize-height={2048}
      shadow-camera-left={-10}
      shadow-camera-right={10}
      shadow-camera-top={10}
      shadow-camera-bottom={-10}
      shadow-camera-near={1}
      shadow-camera-far={50}
      shadow-bias={-0.0004}
      shadow-normalBias={0.03}
    />
  );
}

/* ───────────── bloom ───────────── */

function Bloom() {
  const { gl, scene, camera, size } = useThree();
  const composer = useMemo(() => {
    const c = new EffectComposer(gl);
    c.addPass(new RenderPass(scene, camera));
    c.addPass(new UnrealBloomPass(new THREE.Vector2(size.width, size.height), 0.38, 0.5, 1.15));
    c.addPass(new OutputPass());
    return c;
    // rebuilt only when the renderer, scene or camera change
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gl, scene, camera]);
  useEffect(() => {
    composer.setPixelRatio(gl.getPixelRatio());
    composer.setSize(size.width, size.height);
  }, [composer, gl, size]);
  useEffect(() => () => composer.dispose(), [composer]);
  useFrame(() => composer.render(), 1);
  return null;
}

/* ───────────── scene root ───────────── */

function Content({ mobile, onReady }: { mobile: boolean; onReady: () => void }) {
  const [anchors, setAnchors] = useState<Anchors | null>(null);
  const count = STATIONS.length;
  useEffect(() => {
    if (anchors) onReady();
  }, [anchors, onReady]);
  return (
    <>
      <World onAnchors={setAnchors} mobile={mobile} />
      {anchors && (
        <>
          <Rig anchors={anchors} count={count} shadows={!mobile} />
          <Robot anchors={anchors} count={count} mobile={mobile} />
          <Grass islands={anchors.islands} mobile={mobile} />
          <Fireflies islands={anchors.islands} mobile={mobile} />
        </>
      )}
    </>
  );
}

export default function TourScene({ onReady }: { onReady: () => void }) {
  const [mobile] = useState(() => typeof window !== "undefined" && (window.innerWidth < 768 || matchMedia("(pointer: coarse)").matches));
  useEffect(() => {
    world.count = STATIONS.length;
  }, []);
  return (
    <Canvas
      // offsetWidth/Height: ignore transforms on ancestors when measuring
      resize={{ offsetSize: true, scroll: false }}
      dpr={mobile ? [1, 1.5] : [1, 1.75]}
      shadows={mobile ? false : "soft"}
      camera={{ fov: 36, near: 0.5, far: 700, position: [0, 8, 20] }}
      gl={{ antialias: !mobile, powerPreference: "high-performance" }}
      onCreated={(state) => {
        state.gl.toneMappingExposure = 0.92;
      }}
      aria-hidden
    >
      <Environment />
      <hemisphereLight args={["#9fb0ff", "#4a3428", 0.55]} />
      <directionalLight position={[-12, 6, 10]} intensity={0.45} color="#8fa6ff" />
      <Sky mobile={mobile} />
      <Suspense fallback={null}>
        <Content mobile={mobile} onReady={onReady} />
      </Suspense>
      {!mobile && <Bloom />}
    </Canvas>
  );
}
