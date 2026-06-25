"use client";

interface TrustScoreProps {
  score: number;
}

export default function TrustScore({ score }: TrustScoreProps) {
  const pct = Math.round(score);
  const color =
    pct >= 75 ? "#34d399" : pct >= 50 ? "#a78bfa" : pct >= 30 ? "#fbbf24" : "#f87171";
  const label =
    pct >= 75 ? "HIGH TRUST" : pct >= 50 ? "MODERATE" : pct >= 30 ? "LOW TRUST" : "UNRELIABLE";
  const labelDesc =
    pct >= 75
      ? "Claims are well-supported by authoritative sources"
      : pct >= 50
      ? "Mixed evidence quality — review individual claims"
      : pct >= 30
      ? "Insufficient evidence for many claims"
      : "Multiple claims contradicted by evidence";

  const r = 54;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ;

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="relative w-36 h-36" style={{ filter: `drop-shadow(0 0 12px ${color}22)` }}>
        <svg className="w-full h-full -rotate-90" viewBox="0 0 120 120">
          {/* Track */}
          <circle cx="60" cy="60" r={r} fill="none" stroke="#1e1e2e" strokeWidth="7" />
          {/* Glow layer */}
          <circle
            cx="60" cy="60" r={r} fill="none"
            stroke={color} strokeWidth="7" strokeLinecap="round"
            strokeDasharray={`${dash} ${circ}`}
            opacity="0.2"
            className="blur-[2px]"
          />
          {/* Progress */}
          <circle
            cx="60" cy="60" r={r} fill="none"
            stroke={color} strokeWidth="7" strokeLinecap="round"
            strokeDasharray={`${dash} ${circ}`}
            className="transition-all duration-1000"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-display text-3xl font-extrabold text-chalk leading-none">{pct}</span>
          <span className="font-mono text-[10px] text-ghost/50 mt-0.5">/ 100</span>
        </div>
      </div>
      <div className="text-center">
        <p className="font-mono text-[11px] font-bold tracking-[0.15em]" style={{ color }}>
          {label}
        </p>
        <p className="text-[10px] text-ghost/50 mt-0.5 max-w-[180px] leading-relaxed">{labelDesc}</p>
      </div>
    </div>
  );
}
