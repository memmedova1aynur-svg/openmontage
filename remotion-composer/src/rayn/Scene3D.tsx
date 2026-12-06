import React from "react";
import * as THREE from "three";
import { ThreeCanvas } from "@remotion/three";
import { PerspectiveCamera } from "@react-three/drei";
import { Clapper3D, StudioEnvironment, STICK_W } from "./Clapper3D";

export type Scene3DProps = {
  width: number;
  height: number;
  angle: number;
  glow: number;
  /** 0..1 slow camera push */
  push: number;
  /** camera shake offset (world units) */
  shake: [number, number];
  colors: { black: string; orange: string; ivory: string };
  /** in-plane tilt of the slate (rad). Chosen so the closed strip lines up with the R diagonal. */
  tilt: number;
};

export const FOV = 30;
export const CLAPPER_ROT: [number, number, number] = [-0.05, -0.34, 0];

/** Camera position + look target for a given push / shake. */
export const cameraRig = (push: number, shake: [number, number]) => {
  const pos = new THREE.Vector3(2.4 - 0.25 * push + shake[0], 0.7 - 0.1 * push + shake[1], 10.6 - 1.4 * push);
  const target = new THREE.Vector3(1.05 + shake[0] * 0.6, -1.05 + shake[1] * 0.6, 0);
  return { pos, target };
};

/** Clapper world matrix: lean/turn, then in-plane tilt about the hinge. */
const clapperMatrix = (tilt: number) => {
  const o = new THREE.Object3D();
  o.rotation.set(...CLAPPER_ROT);
  const inner = new THREE.Object3D();
  inner.rotation.set(0, 0, tilt);
  o.add(inner);
  o.updateMatrixWorld(true);
  return inner.matrixWorld.clone();
};

/** Project a clapper-local point to screen pixels. */
export const projectLocal = (
  p: [number, number, number],
  o: { push: number; shake: [number, number]; tilt: number; width: number; height: number },
) => {
  const cam = new THREE.PerspectiveCamera(FOV, o.width / o.height, 0.1, 60);
  const { pos, target } = cameraRig(o.push, o.shake);
  cam.position.copy(pos);
  cam.lookAt(target);
  cam.updateMatrixWorld(true);
  const v = new THREE.Vector3(...p).applyMatrix4(clapperMatrix(o.tilt)).project(cam);
  return [(v.x * 0.5 + 0.5) * o.width, (-v.y * 0.5 + 0.5) * o.height] as [number, number];
};

/** Screen-space endpoints of the orange strip when the clapper is closed. */
export const stripScreen = (o: { push: number; shake: [number, number]; tilt: number; width: number; height: number }) => ({
  a: projectLocal([0.16, 0.006, 0.055], o),
  b: projectLocal([STICK_W, 0.006, 0.055], o),
});

/** Cinematic close shot of the clapper on a seamless ivory cyclorama. */
export const Scene3D: React.FC<Scene3DProps> = ({ width, height, angle, glow, push, shake, colors, tilt }) => {
  const { pos, target } = cameraRig(push, shake);
  return (
    <ThreeCanvas
      width={width}
      height={height}
      shadows="variance"
      gl={{ antialias: true, toneMapping: THREE.ACESFilmicToneMapping, preserveDrawingBuffer: true }}
      style={{ position: "absolute", inset: 0 }}
    >
      <PerspectiveCamera
        makeDefault
        fov={FOV}
        position={[pos.x, pos.y, pos.z]}
        near={0.1}
        far={60}
        onUpdate={(c) => c.lookAt(target)}
      />
      <StudioEnvironment intensity={0.5} />
      <hemisphereLight args={["#fffaf4", "#d9cfc2", 0.5]} />
      <directionalLight
        position={[-3, 5, 6]}
        intensity={2.6}
        color="#fff4e6"
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-radius={14}
        shadow-blurSamples={16}
        shadow-bias={-0.0004}
        shadow-camera-left={-6}
        shadow-camera-right={6}
        shadow-camera-top={6}
        shadow-camera-bottom={-6}
        shadow-camera-near={0.5}
        shadow-camera-far={25}
      />
      {/* warm rim from behind-right: separates the black slate from the ivory */}
      <directionalLight position={[6, 3, -5]} intensity={1.6} color="#ffd9ad" />

      {/* soft shadow catcher behind the slate — background itself stays pure ivory (rendered in 2D) */}
      <mesh position={[0, 0, -0.9]} receiveShadow>
        <planeGeometry args={[40, 40]} />
        <shadowMaterial opacity={0.1} />
      </mesh>

      <group rotation={CLAPPER_ROT}>
        <group rotation={[0, 0, tilt]}>
          <Clapper3D angle={angle} glow={glow} colors={colors} />
        </group>
      </group>
    </ThreeCanvas>
  );
};
