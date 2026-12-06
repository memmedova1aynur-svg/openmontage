import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, Easing } from "remotion";
import { Scene3D, stripScreen } from "./Scene3D";
import { raynDefaults } from "./config";

/** Look-dev composition: frame 0 open, frame 30 mid-close, frame 40 contact. */
export const RaynClapperTest: React.FC = () => {
  const f = useCurrentFrame();
  const angle = interpolate(f, [0, 30, 40], [22, 22, 0], { extrapolateRight: "clamp", easing: Easing.in(Easing.cubic) });
  const glow = interpolate(f, [30, 40, 46], [0, 1, 0.3], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const TILT = -0.385;
  const st = stripScreen({ push: f / 60, shake: [0, 0], tilt: TILT, width: 1080, height: 1920 });
  const label = `strip ${Math.round(st.a[0])},${Math.round(st.a[1])} → ${Math.round(st.b[0])},${Math.round(st.b[1])}  ang ${(Math.atan2(st.b[1] - st.a[1], st.b[0] - st.a[0]) * 180 / Math.PI).toFixed(1)}`;
  return (
    <AbsoluteFill style={{ background: raynDefaults.colors.ivory }}>
      <Scene3D width={1080} height={1920} angle={angle} glow={glow} push={f / 60} shake={[0, 0]} colors={raynDefaults.colors} tilt={TILT} />
    </AbsoluteFill>
  );
};
