import { useEffect, useRef, useState } from "react";
import * as T from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

export type Pose = "idle" | "working" | "review";
export default function Robot({ pose = "idle" }: { pose?: Pose }) {
  const mount = useRef<HTMLDivElement>(null);
  const active = useRef(pose);
  const [ready, setReady] = useState(false);
  active.current = pose;
  useEffect(() => {
    const container = mount.current;
    if (!container) return;
    let renderer: T.WebGLRenderer;
    try {
      renderer = new T.WebGLRenderer({
        alpha: true,
        antialias: true,
        powerPreference: "low-power",
      });
    } catch {
      return;
    }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
    renderer.setClearColor(0, 0);
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.18;
    container.appendChild(renderer.domElement);
    const scene = new T.Scene(),
      camera = new T.PerspectiveCamera(32, 1, 0.1, 80);
    camera.position.set(1.4, 1.05, 7.3);
    camera.lookAt(0, -0.05, 0);
    const pm = new T.PMREMGenerator(renderer),
      room = new RoomEnvironment(),
      env = pm.fromScene(room, 0.04);
    scene.environment = env.texture;
    const bot = new T.Group();
    scene.add(bot);
    const skin = new T.MeshPhysicalMaterial({
      color: 0xe3f1ec,
      roughness: 0.25,
      metalness: 0.38,
      clearcoat: 0.9,
    });
    const porcelain = new T.MeshStandardMaterial({
      color: 0xa1b3b1,
      roughness: 0.34,
      metalness: 0.5,
    });
    const joint = new T.MeshStandardMaterial({
      color: 0x263137,
      metalness: 0.8,
      roughness: 0.27,
    });
    const visor = new T.MeshPhysicalMaterial({
      color: 0x071012,
      metalness: 0.66,
      roughness: 0.14,
      clearcoat: 1,
    });
    const light = new T.MeshBasicMaterial({ color: 0x78f3ed });
    function mesh(
      geo: T.BufferGeometry,
      mat: T.Material,
      group: T.Object3D,
      xyz: number[],
      scale: number[] = [1, 1, 1],
    ) {
      const m = new T.Mesh(geo, mat);
      m.position.set(xyz[0], xyz[1], xyz[2]);
      m.scale.set(scale[0], scale[1], scale[2]);
      group.add(m);
      return m;
    }
    const ball = new T.SphereGeometry(1, 48, 32);
    mesh(ball, skin, bot, [0, 0.04, 0], [0.84, 1.11, 0.63]);
    const face = mesh(
      ball,
      visor,
      bot,
      [0, 0.43, 0.385],
      [0.743, 0.615, 0.375],
    );
    face.rotation.x = -0.2;
    const eyes = [-1, 1].map((sign) =>
      mesh(ball, light, bot, [sign * 0.265, 0.49, 0.733], [0.09, 0.125, 0.027]),
    );
    const badge = mesh(
      new T.CylinderGeometry(0.22, 0.22, 0.04, 6),
      joint,
      bot,
      [0, -0.32, 0.58],
    );
    badge.rotation.x = Math.PI / 2;
    const mark = mesh(
      new T.BoxGeometry(0.074, 0.21, 0.024),
      light,
      bot,
      [-0.045, -0.32, 0.614],
    );
    mark.rotation.z = -0.35;
    const mark2 = mesh(
      new T.BoxGeometry(0.067, 0.147, 0.023),
      light,
      bot,
      [0.049, -0.34, 0.614],
    );
    mark2.rotation.z = 0.37;
    const hands = [-1, 1].map((sign) => {
      mesh(ball, porcelain, bot, [sign * 0.74, 0.19, 0.01], [0.28, 0.3, 0.29]);
      const arm = new T.Group();
      arm.position.set(sign * 0.86, 0.04, 0.04);
      bot.add(arm);
      mesh(ball, joint, arm, [0, -0.16, 0], [0.137, 0.2, 0.14]);
      mesh(ball, skin, arm, [sign * 0.045, -0.39, 0], [0.15, 0.16, 0.15]);
      mesh(new T.CylinderGeometry(0.115, 0.19, 0.49, 32), skin, arm, [
        sign * 0.055,
        -0.77,
        0,
      ]);
      mesh(ball, joint, arm, [sign * 0.055, -1.03, 0], [0.143, 0.11, 0.13]);
      for (let n = -1; n <= 1; n++)
        mesh(
          ball,
          porcelain,
          arm,
          [sign * 0.055 + n * 0.082, -1.13, 0.035 - Math.abs(n) * 0.02],
          [0.044, 0.105, 0.056],
        );
      const flame = mesh(
        new T.ConeGeometry(0.12, 0.65, 20),
        new T.MeshBasicMaterial({
          color: 0xffdf54,
          transparent: true,
          opacity: 0.82,
        }),
        arm,
        [sign * 0.06, -1.47, 0],
      );
      flame.rotation.z = Math.PI;
      return { arm, flame, sign };
    });
    const rings = [0.53, 0.67].map((rad, i) => {
      const r = mesh(
        new T.TorusGeometry(rad, 0.008, 8, 90),
        new T.MeshBasicMaterial({
          color: 0x70cbd2,
          transparent: true,
          opacity: 0.64 - i * 0.22,
        }),
        scene,
        [0, -1.46 - i * 0.06, 0],
      );
      r.rotation.x = Math.PI / 2;
      return r;
    });
    const shell = new T.Group();
    scene.add(shell);
    mesh(
      new T.SphereGeometry(1.49, 32, 24),
      new T.MeshBasicMaterial({
        color: 0x92f258,
        transparent: true,
        opacity: 0.075,
        depthWrite: false,
      }),
      shell,
      [0, 0, 0],
    );
    mesh(
      new T.IcosahedronGeometry(1.49, 2),
      new T.MeshBasicMaterial({
        color: 0x9bf85c,
        wireframe: true,
        transparent: true,
        opacity: 0.26,
      }),
      shell,
      [0, 0, 0],
    );
    const key = new T.DirectionalLight(0xffffff, 3.2);
    key.position.set(-3, 5, 4);
    scene.add(key);
    const edge = new T.DirectionalLight(0x73d9fd, 2.3);
    edge.position.set(3, 1, -2);
    scene.add(edge);
    let frame = 0,
      visible = true,
      last = 0,
      blend = 0,
      hold = 0;
    const mql = matchMedia("(prefers-reduced-motion: reduce)");
    function render(t: number) {
      frame = requestAnimationFrame(render);
      if (!visible || document.hidden || t - last < 32) return;
      last = t;
      const sec = mql.matches ? 0 : t * 0.001;
      blend += (Number(active.current === "working") - blend) * 0.14;
      hold += (Number(active.current === "review") - hold) * 0.14;
      bot.position.y = Math.sin(sec * 1.8) * 0.055 + 0.1 * blend;
      bot.rotation.set(
        0.04 + 0.22 * blend,
        -0.28 + Math.sin(sec * 0.62) * 0.16,
        -0.06 - 0.24 * blend,
      );
      const color =
        active.current === "review"
          ? 0xbdff68
          : active.current === "working"
            ? 0xffd449
            : 0x71efeb;
      light.color.setHex(color);
      eyes.forEach((e) => (e.scale.y = 0.125 - 0.073 * blend - 0.054 * hold));
      hands.forEach(({ arm, flame, sign }) => {
        arm.rotation.set(
          -0.14 - 0.63 * hold,
          0.08 * sign,
          sign * (0.16 + 0.2 * blend - 0.98 * hold),
        );
        flame.visible = blend > 0.3;
      });
      shell.visible = hold > 0.1;
      shell.scale.setScalar(0.92 + 0.08 * hold);
      rings.forEach((r, i) => {
        (r.material as T.MeshBasicMaterial).color.setHex(color);
        r.scale.setScalar(1 + Math.sin(sec * 2 + i) * 0.035);
      });
      renderer.render(scene, camera);
    }
    const size = () => {
      const { width, height } = container.getBoundingClientRect();
      if (width && height) {
        renderer.setSize(width, height, false);
        camera.aspect = width / height;
        camera.updateProjectionMatrix();
      }
    };
    const ro = new ResizeObserver(size);
    ro.observe(container);
    const io = new IntersectionObserver((a) => {
      visible = a[0].isIntersecting;
    });
    io.observe(container);
    size();
    render(100);
    setReady(true);
    return () => {
      cancelAnimationFrame(frame);
      ro.disconnect();
      io.disconnect();
      scene.traverse((o) => {
        if (o instanceof T.Mesh) {
          o.geometry.dispose();
          o.material.dispose();
        }
      });
      room.dispose();
      env.dispose();
      pm.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);
  return (
    <div
      className={"robot " + (ready ? "rendered " : "") + pose}
      aria-hidden="true"
    >
      <div className="robot-poster" />
      <div className="robot-canvas" ref={mount} />
    </div>
  );
}
