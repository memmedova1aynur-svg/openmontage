import React, { useMemo } from "react";
import * as THREE from "three";
import { useThree } from "@react-three/fiber";
import { RoundedBox } from "@react-three/drei";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

/** Diagonal black/ivory slate stripes as a texture. */
const useStripes = (dir: 1 | -1, ivory: string) =>
  useMemo(() => {
    const W = 2048;
    const H = 220;
    const cv = document.createElement("canvas");
    cv.width = W;
    cv.height = H;
    const g = cv.getContext("2d")!;
    g.fillStyle = "#0b0b0b";
    g.fillRect(0, 0, W, H);
    g.fillStyle = ivory;
    const step = 256;
    const sw = 128;
    for (let x = -H * 2; x < W + H * 2; x += step) {
      g.beginPath();
      g.moveTo(x, 0);
      g.lineTo(x + sw, 0);
      g.lineTo(x + sw + dir * H, H);
      g.lineTo(x + dir * H, H);
      g.closePath();
      g.fill();
    }
    const tx = new THREE.CanvasTexture(cv);
    tx.colorSpace = THREE.SRGBColorSpace;
    tx.anisotropy = 8;
    return tx;
  }, [dir, ivory]);

/** Image-based lighting without network: three's procedural studio room. */
export const StudioEnvironment: React.FC<{ intensity?: number }> = ({ intensity = 0.35 }) => {
  const { gl, scene } = useThree();
  useMemo(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const env = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = env;
    (scene as unknown as { environmentIntensity: number }).environmentIntensity = intensity;
    return env;
  }, [gl, scene, intensity]);
  return null;
};

export const STICK_W = 3.0;
const STICK_H = 0.32;
const DEPTH = 0.1;
const BODY_H = 2.25;

type Props = {
  /** top stick opening, degrees (0 = closed) */
  angle: number;
  /** 0..1 orange strip heat */
  glow: number;
  colors: { black: string; orange: string; ivory: string };
};

/**
 * Clapperboard in local units. Origin = hinge pin on the contact line, left end.
 * +x along the sticks, +y up, front face toward +z.
 */
export const Clapper3D: React.FC<Props> = ({ angle, glow, colors }) => {
  const topTex = useStripes(1, colors.ivory);
  const botTex = useStripes(-1, colors.ivory);
  const rad = (angle * Math.PI) / 180;

  const mats = useMemo(() => {
    const black = new THREE.MeshPhysicalMaterial({ color: "#0d0d0d", roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.25 });
    const face = (map: THREE.Texture) =>
      new THREE.MeshPhysicalMaterial({ map, roughness: 0.32, clearcoat: 0.7, clearcoatRoughness: 0.2 });
    const ft = face(topTex);
    const fb = face(botTex);
    return {
      top: [black, black, black, black, ft, ft],
      bot: [black, black, black, black, fb, fb],
    };
  }, [topTex, botTex]);

  return (
    <group>
      {/* slate body */}
      <RoundedBox
        args={[STICK_W, BODY_H, DEPTH]}
        radius={0.035}
        smoothness={4}
        position={[STICK_W / 2, -STICK_H - 0.04 - BODY_H / 2, 0]}
        castShadow
        receiveShadow
      >
        <meshPhysicalMaterial color="#0a0a0a" roughness={0.62} clearcoat={0.15} clearcoatRoughness={0.6} />
      </RoundedBox>
      {/* subtle chalk rules on the slate (no copy) */}
      {[-0.95, -1.6, -2.15].map((y) => (
        <mesh key={y} position={[STICK_W / 2, y, DEPTH / 2 + 0.002]}>
          <planeGeometry args={[STICK_W - 0.3, 0.012]} />
          <meshBasicMaterial color={colors.ivory} transparent opacity={0.16} />
        </mesh>
      ))}
      {[0.36, 0.68].map((fx) => (
        <mesh key={fx} position={[STICK_W * fx, -1.275, DEPTH / 2 + 0.002]}>
          <planeGeometry args={[0.012, 0.65]} />
          <meshBasicMaterial color={colors.ivory} transparent opacity={0.16} />
        </mesh>
      ))}

      {/* bottom stick (fixed) */}
      <mesh position={[STICK_W / 2, -STICK_H / 2, 0]} material={mats.bot} castShadow receiveShadow>
        <boxGeometry args={[STICK_W, STICK_H, DEPTH]} />
      </mesh>

      {/* top stick — rotates about the hinge */}
      <group rotation={[0, 0, rad]}>
        <mesh position={[STICK_W / 2, STICK_H / 2 + 0.012, 0]} material={mats.top} castShadow receiveShadow>
          <boxGeometry args={[STICK_W, STICK_H, DEPTH]} />
        </mesh>
        {/* the orange light strip on the striking edge */}
        <mesh position={[STICK_W / 2 + 0.08, 0.006, 0]}>
          <boxGeometry args={[STICK_W - 0.16, 0.016, DEPTH + 0.008]} />
          <meshBasicMaterial color={colors.orange} toneMapped={false} />
        </mesh>
      </group>

      {/* hinge */}
      <mesh position={[0.1, 0, 0]} rotation={[Math.PI / 2, 0, 0]} castShadow>
        <cylinderGeometry args={[0.065, 0.065, DEPTH + 0.05, 32]} />
        <meshStandardMaterial color="#9a958f" metalness={1} roughness={0.28} />
      </mesh>
      <mesh position={[0.1, 0, DEPTH / 2 + 0.026]}>
        <cylinderGeometry args={[0.03, 0.03, 0.004, 24]} />
        <meshStandardMaterial color="#222" metalness={0.8} roughness={0.4} />
      </mesh>

      {/* orange light spilling from the strip onto the sticks */}
      <pointLight position={[STICK_W * 0.55, 0.02, 0.35]} color={colors.orange} intensity={0.15 + 1.0 * glow} distance={1.2} decay={2} />
    </group>
  );
};
