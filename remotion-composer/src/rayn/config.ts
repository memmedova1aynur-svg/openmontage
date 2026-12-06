/**
 * RAYN AGENCY — "Tezliklə" Reels.
 * Everything you are likely to change lives here: colours, text, timing, layout.
 * All times are in SECONDS. The video is 1080×1920 @ 30 fps.
 *
 * These are also the Remotion props of the composition, so you can tweak them live
 * in Remotion Studio (`npx remotion studio`) or pass `--props='{...}'` at render time.
 */
export type RaynConfig = {
  colors: {
    black: string;
    orange: string;
    ivory: string;
  };
  text: {
    /** The only line of copy. Rendered in Manrope SemiBold (600). */
    headline: string;
    fontSize: number;
    letterSpacingEm: number;
    /** Small orange dash under the headline. */
    showDash: boolean;
  };
  /** Path inside /public. Replace this file with the official RAYN SVG. */
  logoSrc: string;
  logo: {
    /** Rendered logo width in px. */
    width: number;
    /** Top edge of the logo in px (Instagram safe zone ≈ 250 – 1500). */
    top: number;
    /**
     * Where the orange diagonal of the R sits inside the SVG (in SVG user units)
     * and its angle in degrees. The light beam flies in along this line and
     * "becomes" the R's diagonal. Values below match public/rayn/logo.svg.
     */
    beamCenter: [number, number];
    beamAngleDeg: number;
    beamLength: number;
  };
  /** Gap between logo bottom and headline baseline area, px. */
  headlineGap: number;
  timing: {
    /** Clapper starts snapping shut (after a small anticipation lift). */
    anticipation: number;
    /** Exact moment the sticks touch — the clap sound is placed on this frame. */
    contact: number;
    /** How long the light beam needs to sweep the whole frame to black. */
    sweepDuration: number;
    /** Beam slides in along the R diagonal. */
    beamArrive: number;
    logoIn: number;
    agencyIn: number;
    headlineIn: number;
    /** Total length. Final composition is fully built by ~headlineIn + 0.6 s. */
    duration: number;
  };
  clapper: {
    /** How far the top stick is open at the start, degrees. */
    openAngle: number;
    /** Clapper scale — bigger = closer, more cinematic crop. */
    scale: number;
    /** Hinge position on screen (px) at the start. */
    hinge: [number, number];
  };
  audio: {
    enabled: boolean;
    src: string;
    volume: number;
  };
};

export const raynDefaults: RaynConfig = {
  colors: {
    black: "#000000",
    orange: "#FF9100",
    ivory: "#FFFAF4",
  },
  text: {
    headline: "Tezliklə",
    fontSize: 84,
    letterSpacingEm: 0.005,
    showDash: true,
  },
  logoSrc: "rayn/logo.svg",
  logo: {
    width: 660,
    top: 640,
    beamCenter: [69.79, 87.38],
    beamAngleDeg: 26.44,
    beamLength: 68.8,
  },
  headlineGap: 92,
  timing: {
    anticipation: 1.2,
    contact: 1.7,
    sweepDuration: 0.6,
    beamArrive: 2.7,
    logoIn: 2.78,
    agencyIn: 3.2,
    headlineIn: 3.45,
    duration: 6.8,
  },
  clapper: {
    openAngle: 24,
    scale: 1.08,
    hinge: [120, 640],
  },
  audio: {
    enabled: true,
    src: "rayn/rayn_tezlikle_audio.wav",
    volume: 1,
  },
};

export const RAYN_FPS = 30;
export const RAYN_W = 1080;
export const RAYN_H = 1920;
