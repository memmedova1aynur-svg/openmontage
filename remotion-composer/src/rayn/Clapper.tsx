import React from "react";

/**
 * A film clapperboard drawn in local coordinates.
 * Origin (0,0) = the hinge pin, which sits on the contact line between the two sticks.
 * +x runs along the sticks, +y points down into the slate body.
 * The top stick rotates about the hinge by `angle` degrees (0 = closed).
 */
export const CLAP_L = 1000; // stick length
const STICK_H = 84;
const BODY_Y = 96;
const BODY_H = 820;

type Props = {
  angle: number;
  /** 0..1 travelling highlight along the orange strip. -1 = off. */
  glint: number;
  /** 0..1 how hot the orange strip glows. */
  glow: number;
  colors: { black: string; orange: string; ivory: string };
  /** Earlier angles of the top stick, drawn faintly as a motion smear during the fast close. */
  trail?: number[];
};

export const Clapper: React.FC<Props> = ({ angle, glint, glow, colors, trail = [] }) => {
  const { black, orange, ivory } = colors;
  const stripes = (id: string, rot: number) => (
    <pattern id={id} width={128} height={128} patternUnits="userSpaceOnUse" patternTransform={`rotate(${rot})`}>
      <rect width={128} height={128} fill={black} />
      <rect width={64} height={128} fill={ivory} />
    </pattern>
  );
  return (
    <g>
      <defs>
        {stripes("rc-str-top", 40)}
        {stripes("rc-str-bot", -40)}
        <linearGradient id="rc-stick-shade" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fff" stopOpacity={0.16} />
          <stop offset="0.18" stopColor="#fff" stopOpacity={0} />
          <stop offset="0.75" stopColor="#000" stopOpacity={0} />
          <stop offset="1" stopColor="#000" stopOpacity={0.32} />
        </linearGradient>
        <linearGradient id="rc-body" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#1c1b1a" />
          <stop offset="0.45" stopColor="#0b0b0b" />
          <stop offset="1" stopColor="#050505" />
        </linearGradient>
        <linearGradient id="rc-glint" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#fff" stopOpacity={0} />
          <stop offset="0.5" stopColor="#FFF4E2" stopOpacity={1} />
          <stop offset="1" stopColor="#fff" stopOpacity={0} />
        </linearGradient>
        <radialGradient id="rc-pin" cx="0.35" cy="0.3" r="0.8">
          <stop offset="0" stopColor="#8a8580" />
          <stop offset="0.45" stopColor="#3a3836" />
          <stop offset="1" stopColor="#111" />
        </radialGradient>
        <filter id="rc-soft" x="-20%" y="-60%" width="140%" height="220%">
          <feGaussianBlur stdDeviation={34} />
        </filter>
        <filter id="rc-stripglow" x="-5%" y="-400%" width="110%" height="900%">
          <feGaussianBlur stdDeviation={7} />
        </filter>
        <clipPath id="rc-top-clip">
          <rect x={0} y={-STICK_H} width={CLAP_L} height={STICK_H} rx={7} />
        </clipPath>
      </defs>

      {/* contact shadow on the ivory surface */}
      <rect x={40} y={BODY_Y + 60} width={CLAP_L} height={BODY_H} rx={30} fill="#3b2a18" opacity={0.28} filter="url(#rc-soft)" />

      {/* slate body */}
      <rect x={0} y={BODY_Y} width={CLAP_L} height={BODY_H} rx={26} fill="url(#rc-body)" />
      <rect x={1.5} y={BODY_Y + 1.5} width={CLAP_L - 3} height={BODY_H - 3} rx={25} fill="none" stroke="#fff" strokeOpacity={0.07} strokeWidth={3} />
      {/* chalk rules — no copy on the slate, just structure */}
      <g stroke={ivory} strokeOpacity={0.16} strokeWidth={4} strokeLinecap="round">
        <line x1={48} y1={BODY_Y + 250} x2={CLAP_L - 48} y2={BODY_Y + 250} />
        <line x1={48} y1={BODY_Y + 470} x2={CLAP_L - 48} y2={BODY_Y + 470} />
        <line x1={48} y1={BODY_Y + 660} x2={CLAP_L - 48} y2={BODY_Y + 660} />
        <line x1={CLAP_L * 0.36} y1={BODY_Y + 250} x2={CLAP_L * 0.36} y2={BODY_Y + 470} />
        <line x1={CLAP_L * 0.68} y1={BODY_Y + 250} x2={CLAP_L * 0.68} y2={BODY_Y + 470} />
        <line x1={CLAP_L * 0.5} y1={BODY_Y + 470} x2={CLAP_L * 0.5} y2={BODY_Y + 660} />
      </g>

      {/* bottom (fixed) stick */}
      <rect x={0} y={4} width={CLAP_L} height={STICK_H} rx={7} fill="url(#rc-str-bot)" />
      <rect x={0} y={4} width={CLAP_L} height={STICK_H} rx={7} fill="url(#rc-stick-shade)" />
      {/* hinge plate */}
      <rect x={-6} y={-18} width={70} height={110} rx={10} fill="#141414" />
      <rect x={-6} y={-18} width={70} height={110} rx={10} fill="none" stroke="#fff" strokeOpacity={0.08} strokeWidth={2} />

      {/* motion smear of the top stick */}
      {trail.map((a, i) => (
        <g key={i} transform={`rotate(${-a} 26 0)`} opacity={0.16 + 0.08 * i}>
          <rect x={0} y={-STICK_H} width={CLAP_L} height={STICK_H} rx={7} fill="url(#rc-str-top)" />
          <rect x={60} y={-6} width={CLAP_L - 66} height={6} fill={orange} />
        </g>
      ))}

      {/* top (moving) stick — rotates about the hinge pin */}
      <g transform={`rotate(${-angle} 26 0)`}>
        <g clipPath="url(#rc-top-clip)">
          <rect x={0} y={-STICK_H} width={CLAP_L} height={STICK_H} fill="url(#rc-str-top)" />
          <rect x={0} y={-STICK_H} width={CLAP_L} height={STICK_H} fill="url(#rc-stick-shade)" />
        </g>
        {/* the orange light strip on the striking edge */}
        <rect x={60} y={-9} width={CLAP_L - 66} height={9} fill={orange} opacity={0.55 + 0.45 * glow} filter="url(#rc-stripglow)" />
        <rect x={60} y={-6} width={CLAP_L - 66} height={6} fill={orange} />
        <rect x={60} y={-4.5} width={CLAP_L - 66} height={2} fill="#FFD9A6" opacity={0.35 + 0.65 * glow} />
        {glint >= 0 && glint <= 1 && (
          <rect x={60 + (CLAP_L - 66) * glint - 110} y={-7} width={220} height={8} fill="url(#rc-glint)" opacity={0.9} />
        )}
      </g>

      {/* hinge pin */}
      <circle cx={26} cy={0} r={17} fill="url(#rc-pin)" />
      <circle cx={26} cy={0} r={5} fill="#0a0a0a" />
    </g>
  );
};
