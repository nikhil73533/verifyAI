import { Claim } from "@/types";
import { verdictClass, verdictIcon, formatTimestamp } from "@/services/api";

interface TimelineProps {
  claims: Claim[];
  videoDuration?: number | null;
}

const VERDICT_DOT: Record<string, string> = {
  True: "bg-signal",
  False: "bg-danger",
  "Partially True": "bg-partial",
  Misleading: "bg-caution",
  Unverifiable: "bg-ghost/50",
};

export default function Timeline({ claims, videoDuration }: TimelineProps) {
  if (!claims.length) return null;

  const maxTime = videoDuration || Math.max(...claims.map((c) => c.timestamp || 0));

  return (
    <div className="glass-card p-5 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="font-mono text-[11px] text-ghost/60 tracking-widest uppercase">Claim Timeline</h2>
        <span className="font-mono text-[10px] text-ghost/40">{claims.length} claims mapped</span>
      </div>

      {/* Scrubber */}
      <div className="relative h-10">
        <div className="absolute inset-y-0 left-0 right-0 my-auto h-px bg-wire/60" />
        {/* start / end labels */}
        <span className="absolute left-0 bottom-0 font-mono text-[10px] text-ghost/40">0:00</span>
        <span className="absolute right-0 bottom-0 font-mono text-[10px] text-ghost/40">
          {formatTimestamp(maxTime)}
        </span>

        {claims.map((claim) => {
          const pct = maxTime > 0 ? ((claim.timestamp || 0) / maxTime) * 100 : 0;
          const dotColor = VERDICT_DOT[claim.verdict || "Unverifiable"] || "bg-ghost/50";
          const priority = claim.priority || 3;
          const size = priority >= 4 ? "w-3.5 h-3.5" : priority >= 3 ? "w-2.5 h-2.5" : "w-2 h-2";

          return (
            <div
              key={claim.id}
              className="absolute -translate-x-1/2 top-1/2 -translate-y-1/2 group cursor-pointer"
              style={{ left: `${Math.min(97, Math.max(3, pct))}%` }}
            >
              <span
                className={`block ${size} rounded-full border-2 border-ink-soft ${dotColor} hover:scale-[1.8] transition-all duration-200`}
                title={`${formatTimestamp(claim.timestamp)} [P${priority}]: ${claim.claim_text.slice(0, 100)}`}
              />
              {/* Tooltip on hover */}
              <div className="absolute bottom-full mb-2 left-1/2 -translate-x-1/2 w-48 glass-card p-2 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-10">
                <p className="text-[10px] text-chalk leading-snug line-clamp-3">{claim.claim_text}</p>
                <div className="flex items-center gap-2 mt-1">
                  <span className={`font-mono text-[9px] font-bold ${verdictClass(claim.verdict).split(" ")[0]}`}>
                    {claim.verdict}
                  </span>
                  <span className="font-mono text-[9px] text-ghost/50">
                    {formatTimestamp(claim.timestamp)}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-3">
        {Object.entries(VERDICT_DOT).map(([v, cls]) => (
          <span key={v} className="flex items-center gap-1.5 font-mono text-[10px] text-ghost/50">
            <span className={`w-2 h-2 rounded-full ${cls}`} />
            {v}
          </span>
        ))}
        <span className="font-mono text-[10px] text-ghost/30 ml-2">
          (dot size = priority)
        </span>
      </div>
    </div>
  );
}
