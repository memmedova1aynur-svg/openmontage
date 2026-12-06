import React, { useMemo } from "react";
import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Easing,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { Clapper, CLAP_L } from "../rayn/Clapper";
import { RaynConfig, raynDefaults, RAYN_FPS, RAYN_W, RAYN_H } from "../rayn/config";
import { loadRaynFonts, RAYN_FONT } from "../rayn/fonts";
import { useRaynLogo } from "../rayn/useRaynLogo";

loadRaynFonts();

export type RaynTezlikleProps = RaynConfig;

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
const easeInOut = Easing.bezier(0.65, 0, 0.35, 1);
const sweepEase = Easing.bezier(0.45, 0, 0.18, 1);
const p = (t: number, a: number, b: number, e: (x: number) => number = easeOut) =>
  interpolate(t, [a, b], [0, 1], { ...clamp, easing: e });
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

export const raynCalculateMetadata: CalculateMetadataFunction<RaynTezlikleProps> = ({ props }) => ({
  durationInFrames: Math.round(props.timing.duration * RAYN_FPS),
  fps: RAYN_FPS,
  width: RAYN_W,
  height: RAYN_H,
});

/** Frame-exact impact shake (px), applied from the contact frame on. */
const SHAKE: [number, number, number][] = [
  [0, 0, 0],
  [13, -9, 0.45],
  [-10, 7, -0.35],
  [7, -5, 0.22],
  [-4, 3, -0.12],
  [2, -1.5, 0.06],
  [-1, 0.6, 0],
];

/** Top-stick angle (deg) over time: breathing → anticipation lift → accelerating snap → tiny rebound. */
const stickAngle = (t: number, c: RaynConfig) => {
  const { anticipation: ta, contact: tc } = c.timing;
  const open = c.clapper.openAngle;
  const breathe = (x: number) => open + 0.9 * Math.sin(x * Math.PI * 2 * 0.55);
  const liftEnd = ta + (tc - ta) * 0.6;
  if (t < ta) return breathe(t);
  if (t < liftEnd) return lerp(breathe(ta), open + 6, p(t, ta, liftEnd, easeOut));
  if (t < tc) {
    const k = interpolate(t, [liftEnd, tc], [0, 1], clamp);
    return (open + 6) * (1 - Math.pow(k, 3));
  }
  const dt = t - tc;
  return 2.6 * Math.exp(-dt * 16) * Math.abs(Math.sin((Math.PI * dt) / 0.1));
};

type BeamProps = {
  y: number;
  dir: -1 | 1; // direction of travel in beam-local y
  x0: number;
  x1: number;
  intensity: number;
  orange: string;
};

/** A line of light at beam-local y, spanning x0..x1. */
const Beam: React.FC<BeamProps> = ({ y, dir, x0, x1, intensity, orange }) => {
  const w = x1 - x0;
  const lead = 240;
  const trail = 360;
  return (
    <g opacity={intensity}>
      {/* warm light falling ahead of the beam (onto the ivory) */}
      <rect x={x0} y={dir < 0 ? y - lead : y} width={w} height={lead} fill={`url(#rb-fade-${dir < 0 ? "up" : "down"})`} opacity={0.32} />
      {/* light spill trailing into the black */}
      <rect x={x0} y={dir < 0 ? y : y - trail} width={w} height={trail} fill={`url(#rb-fade-${dir < 0 ? "down" : "up"})`} opacity={0.55} />
      {/* broad glow */}
      <rect x={x0} y={y - 70} width={w} height={140} fill="url(#rb-glow)" />
      {/* hot core */}
      <rect x={x0} y={y - 5} width={w} height={10} fill={orange} />
      <rect x={x0} y={y - 2} width={w} height={4} fill="#FFE6C2" />
    </g>
  );
};

export const RaynTezlikle: React.FC<RaynTezlikleProps> = (props) => {
  const c = props;
  const { black, orange, ivory } = c.colors;
  const frame = useCurrentFrame();
  const t = frame / RAYN_FPS;
  const T = c.timing;
  const tc = T.contact;
  const logo = useRaynLogo(c.logoSrc, ivory);

  const theta = c.logo.beamAngleDeg;
  const thRad = (theta * Math.PI) / 180;
  const S = c.clapper.scale;
  const [hx, hy] = c.clapper.hinge;

  // ── camera ────────────────────────────────────────────────────────────────
  const push = 1 + 0.055 * p(t, 0, tc, easeInOut) + 0.015 * p(t, tc, tc + 0.5, easeOut);
  const fi = frame - Math.round(tc * RAYN_FPS);
  const [sx, sy, sr] = fi >= 0 && fi < SHAKE.length ? SHAKE[fi] : [0, 0, 0];
  const camOrigin = [hx + 420, hy + 260];
  const camera = `translate(${sx} ${sy}) rotate(${sr} ${camOrigin[0]} ${camOrigin[1]}) translate(${camOrigin[0]} ${camOrigin[1]}) scale(${push}) translate(${-camOrigin[0]} ${-camOrigin[1]})`;

  // ── clapper ───────────────────────────────────────────────────────────────
  const angle = stickAngle(t, c);
  const dtF = 1 / RAYN_FPS;
  const closing = t > T.anticipation && t <= tc + 0.001;
  // one faint smear copy half a frame back — reads as motion blur on the fast snap
  const trail = closing && t > tc - 0.12 ? [stickAngle(t - dtF * 0.5, c)].filter((a) => Math.abs(a - angle) > 2) : [];
  const glint = interpolate(t, [0.35, 1.25], [0, 1], { ...clamp, easing: easeInOut });
  const stripGlow = p(t, T.anticipation, tc, Easing.in(Easing.quad));

  // ── light sweep ───────────────────────────────────────────────────────────
  const ign = p(t, tc, tc + 0.14, easeOut);
  const bx0 = lerp(60 * S, -3200, ign);
  const bx1 = lerp(CLAP_L * S, 3200, ign);
  const s1 = 1450 * p(t, tc + 0.02, tc + 0.02 + T.sweepDuration, sweepEase); // up-right → off frame
  const s2 = 1650 * p(t, tc + 0.02, tc + 0.02 + T.sweepDuration * 0.85, sweepEase); // down-left → off frame
  const sweepOn = t >= tc;
  const flash = sweepOn ? 1 - p(t, tc, tc + 0.28, easeOut) : 0;
  const haze = sweepOn ? interpolate(t, [tc + 0.12, tc + 0.45, T.beamArrive - 0.1], [0, 0.45, 0], clamp) : 0;

  // ── logo placement (screen space) ─────────────────────────────────────────
  const vb = logo?.viewBox ?? [0, 0, 348.5, 122.6];
  const lw = c.logo.width;
  const ls = lw / vb[2];
  const lh = vb[3] * ls;
  const lLeft = (RAYN_W - lw) / 2;
  const lTop = c.logo.top;
  const [bcx, bcy] = c.logo.beamCenter;
  const legX = lLeft + (bcx - vb[0]) * ls;
  const legY = lTop + (bcy - vb[1]) * ls;
  const legLen = c.logo.beamLength * ls;

  // ── beam slides in along the R diagonal ───────────────────────────────────
  const slideStart = T.beamArrive - 0.55;
  const sp = p(t, slideStart, T.beamArrive, Easing.bezier(0.2, 0.75, 0.15, 1));
  const slideOn = t >= slideStart && t < T.beamArrive + 0.35;
  const slideD = 1700 * (1 - sp);
  const slideTail = 820 * (1 - sp) + 20;
  const slideFade = 1 - p(t, T.beamArrive, T.beamArrive + 0.3, easeOut);
  const arrive = p(t, T.beamArrive - 0.04, T.beamArrive + 0.12, easeOut);
  const landPulse = interpolate(t, [T.beamArrive - 0.05, T.beamArrive + 0.05, T.beamArrive + 0.8], [0, 1, 0], clamp);

  // ── logo reveal ───────────────────────────────────────────────────────────
  const rv = p(t, T.logoIn, T.logoIn + 0.85, Easing.bezier(0.3, 0.1, 0.2, 1));
  const revealR = lerp(0, 240, rv);
  const feather = 34 * Math.min(1, rv * 5);
  const logoScale = 1 + 0.06 * (1 - p(t, T.beamArrive, T.logoIn + 1.2, easeOut));
  const ag = p(t, T.agencyIn, T.agencyIn + 0.7, easeOut);
  const hd = p(t, T.headlineIn, T.headlineIn + 0.8, easeOut);
  const dash = p(t, T.headlineIn + 0.35, T.headlineIn + 0.95, easeOut);
  const settle = 1 + 0.02 * p(t, T.headlineIn + 0.6, T.duration, Easing.linear);
  const glintT = interpolate(t, [T.headlineIn + 1.3, T.headlineIn + 2.0], [-1, 1], { ...clamp, easing: easeInOut });
  const finalOn = t >= T.beamArrive - 0.6;

  const headlineTop = lTop + lh + c.headlineGap;

  const hingeTf = `translate(${hx} ${hy}) rotate(${theta})`;

  return (
    <AbsoluteFill style={{ backgroundColor: black }}>
      {/* ───────── opening: ivory + clapper + light sweep ───────── */}
      {t < T.beamArrive + 0.4 && (
        <svg width={RAYN_W} height={RAYN_H} viewBox={`0 0 ${RAYN_W} ${RAYN_H}`} style={{ position: "absolute", inset: 0 }}>
          <defs>
            <radialGradient id="rb-bg" cx="0.45" cy="0.38" r="0.85">
              <stop offset="0" stopColor={ivory} />
              <stop offset="0.7" stopColor={ivory} />
              <stop offset="1" stopColor="#EFE6DA" />
            </radialGradient>
            <linearGradient id="rb-fade-up" x1="0" y1="1" x2="0" y2="0">
              <stop offset="0" stopColor={orange} stopOpacity={1} />
              <stop offset="0.35" stopColor={orange} stopOpacity={0.35} />
              <stop offset="1" stopColor={orange} stopOpacity={0} />
            </linearGradient>
            <linearGradient id="rb-fade-down" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={orange} stopOpacity={1} />
              <stop offset="0.35" stopColor={orange} stopOpacity={0.35} />
              <stop offset="1" stopColor={orange} stopOpacity={0} />
            </linearGradient>
            <linearGradient id="rb-glow" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={orange} stopOpacity={0} />
              <stop offset="0.3" stopColor={orange} stopOpacity={0.18} />
              <stop offset="0.45" stopColor={orange} stopOpacity={0.6} />
              <stop offset="0.5" stopColor="#FFB04A" stopOpacity={0.95} />
              <stop offset="0.55" stopColor={orange} stopOpacity={0.6} />
              <stop offset="0.7" stopColor={orange} stopOpacity={0.18} />
              <stop offset="1" stopColor={orange} stopOpacity={0} />
            </linearGradient>
            <radialGradient id="rb-haze">
              <stop offset="0" stopColor={orange} stopOpacity={0.55} />
              <stop offset="0.5" stopColor={orange} stopOpacity={0.18} />
              <stop offset="1" stopColor={orange} stopOpacity={0} />
            </radialGradient>
            <radialGradient id="rb-flash">
              <stop offset="0" stopColor="#FFF6E8" stopOpacity={1} />
              <stop offset="0.25" stopColor="#FFC170" stopOpacity={0.85} />
              <stop offset="0.6" stopColor={orange} stopOpacity={0.35} />
              <stop offset="1" stopColor={orange} stopOpacity={0} />
            </radialGradient>
          </defs>

          <rect width={RAYN_W} height={RAYN_H} fill="url(#rb-bg)" />

          <g transform={camera}>
            <g transform={`${hingeTf} scale(${S})`}>
              <Clapper angle={angle} glint={t < 1.3 ? glint : -1} glow={stripGlow} colors={c.colors} trail={trail} />
            </g>

            {sweepOn && (
              <g transform={hingeTf}>
                {/* darkness left behind by the light */}
                <rect x={-4000} y={-s1} width={8000} height={s1 + s2} fill={black} />
                {/* light leaves glowing haze in the dark */}
                <ellipse cx={CLAP_L * S * 0.45} cy={0} rx={1500} ry={420} fill="url(#rb-haze)" opacity={haze} />
                <Beam y={-s1} dir={-1} x0={bx0} x1={bx1} intensity={1} orange={orange} />
                <Beam y={s2} dir={1} x0={bx0} x1={bx1} intensity={0.7} orange={orange} />
                {/* clap ignition flash on the strip */}
                <ellipse
                  cx={CLAP_L * S * 0.5}
                  cy={0}
                  rx={lerp(260, 1500, 1 - flash)}
                  ry={lerp(46, 300, 1 - flash)}
                  fill="url(#rb-flash)"
                  opacity={flash}
                  style={{ mixBlendMode: "screen" }}
                />
              </g>
            )}
          </g>
          {/* exposure pop on the clap */}
          {sweepOn && <rect width={RAYN_W} height={RAYN_H} fill="#FFF3E0" opacity={0.12 * Math.pow(flash, 4)} />}
        </svg>
      )}

      {/* ───────── final: logo + headline on black ───────── */}
      {finalOn && (
        <AbsoluteFill style={{ transform: `scale(${settle})`, transformOrigin: `540px ${lTop + lh * 0.9}px` }}>
          <svg width={RAYN_W} height={RAYN_H} viewBox={`0 0 ${RAYN_W} ${RAYN_H}`} style={{ position: "absolute", inset: 0 }}>
            <defs>
              <linearGradient id="rs-streak" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="#FFF1DC" stopOpacity={1} />
                <stop offset="0.08" stopColor="#FFB451" stopOpacity={1} />
                <stop offset="0.4" stopColor={orange} stopOpacity={0.75} />
                <stop offset="1" stopColor={orange} stopOpacity={0} />
              </linearGradient>
              <linearGradient id="rs-streak-glow" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor={orange} stopOpacity={0} />
                <stop offset="0.5" stopColor={orange} stopOpacity={0.5} />
                <stop offset="1" stopColor={orange} stopOpacity={0} />
              </linearGradient>
              <radialGradient id="rs-pulse">
                <stop offset="0" stopColor="#FFC67A" stopOpacity={0.9} />
                <stop offset="0.35" stopColor={orange} stopOpacity={0.35} />
                <stop offset="1" stopColor={orange} stopOpacity={0} />
              </radialGradient>
            </defs>

            {/* landing glow behind the R diagonal */}
            <g transform={`translate(${legX} ${legY}) rotate(${theta})`}>
              <ellipse cx={0} cy={0} rx={legLen * 2.6} ry={legLen * 0.9} fill="url(#rs-pulse)" opacity={landPulse * 0.9} />
              {slideOn && (
                <g opacity={slideFade}>
                  <rect x={slideD - legLen / 2} y={-46} width={legLen + slideTail} height={92} fill="url(#rs-streak-glow)" />
                  <rect x={slideD - legLen / 2} y={-9} width={legLen + slideTail} height={18} rx={9} fill="url(#rs-streak)" />
                </g>
              )}
            </g>
          </svg>

          {logo && (
            <svg
              width={lw}
              height={lh}
              viewBox={vb.join(" ")}
              style={{ position: "absolute", left: lLeft, top: lTop, overflow: "visible" }}
            >
              <defs>
                <linearGradient id="rl-fe-a" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#fff" stopOpacity={0} />
                  <stop offset="1" stopColor="#fff" stopOpacity={1} />
                </linearGradient>
                <linearGradient id="rl-fe-b" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#fff" stopOpacity={1} />
                  <stop offset="1" stopColor="#fff" stopOpacity={0} />
                </linearGradient>
                <mask id="rl-reveal" maskUnits="userSpaceOnUse" x={vb[0] - 200} y={vb[1] - 200} width={vb[2] + 400} height={vb[3] + 400}>
                  <g transform={`translate(${bcx} ${bcy}) rotate(${theta})`}>
                    <rect x={-800} y={-revealR} width={1600} height={revealR * 2} fill="#fff" />
                    <rect x={-800} y={-revealR - feather} width={1600} height={feather} fill="url(#rl-fe-a)" />
                    <rect x={-800} y={revealR} width={1600} height={feather} fill="url(#rl-fe-b)" />
                  </g>
                </mask>
                <linearGradient id="rl-edge" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0" stopColor={orange} stopOpacity={0} />
                  <stop offset="0.5" stopColor="#FFB451" stopOpacity={1} />
                  <stop offset="1" stopColor={orange} stopOpacity={0} />
                </linearGradient>
                {logo.beam && (
                  <clipPath id="rl-beam-clip" dangerouslySetInnerHTML={{ __html: logo.beam }} />
                )}
                <linearGradient id="rl-glint" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0" stopColor="#fff" stopOpacity={0} />
                  <stop offset="0.5" stopColor="#FFF4E4" stopOpacity={0.75} />
                  <stop offset="1" stopColor="#fff" stopOpacity={0} />
                </linearGradient>
              </defs>
              <g dangerouslySetInnerHTML={{ __html: logo.defs }} />
              <g transform={`translate(${bcx} ${bcy}) scale(${logoScale}) translate(${-bcx} ${-bcy})`}>
                <g mask="url(#rl-reveal)" opacity={rv > 0 ? 1 : 0} fill={ivory} dangerouslySetInnerHTML={{ __html: logo.main }} />
                {logo.beam && <g opacity={arrive} fill={ivory} dangerouslySetInnerHTML={{ __html: logo.beam }} />}
                {logo.agency && (
                  <g
                    opacity={ag}
                    transform={`translate(0 ${(1 - ag) * 6})`}
                    fill={ivory}
                    dangerouslySetInnerHTML={{ __html: logo.agency }}
                  />
                )}
                {logo.beam && glintT > -1 && glintT < 1 && (
                  <g clipPath="url(#rl-beam-clip)">
                    <g transform={`translate(${bcx} ${bcy}) rotate(${theta})`}>
                      <rect x={glintT * 60 - 14} y={-30} width={28} height={60} fill="url(#rl-glint)" />
                    </g>
                  </g>
                )}
              </g>
            </svg>
          )}

          {/* headline */}
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top: headlineTop - 40,
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
            }}
          >
            <div style={{ overflow: "hidden", padding: "40px 60px 40px" }}>
              <div
                style={{
                  fontFamily: `${RAYN_FONT}, sans-serif`,
                  fontWeight: 600,
                  fontSize: c.text.fontSize,
                  lineHeight: 1.15,
                  letterSpacing: `${lerp(0.08, c.text.letterSpacingEm, hd)}em`,
                  color: ivory,
                  transform: `translateY(${(1 - hd) * 70}%)`,
                  opacity: hd,
                  filter: hd < 0.999 ? `blur(${(1 - hd) * 6}px)` : undefined,
                  whiteSpace: "nowrap",
                  fontFeatureSettings: '"kern" 1',
                }}
              >
                {c.text.headline}
              </div>
            </div>
            {c.text.showDash && (
              <div
                style={{
                  marginTop: -10,
                  width: 70 * dash,
                  height: 6,
                  borderRadius: 3,
                  backgroundColor: orange,
                  boxShadow: `0 0 18px ${orange}88`,
                }}
              />
            )}
          </div>
        </AbsoluteFill>
      )}

      {c.audio.enabled && <Audio src={staticFile(c.audio.src)} volume={c.audio.volume} />}
    </AbsoluteFill>
  );
};

export const raynTezlikleDefaults: RaynTezlikleProps = raynDefaults;
