import { ScoreStats } from "@/types";

interface StatsCardProps {
  stats: ScoreStats;
}

const VERDICT_ITEMS = [
  { key: "true_claims" as const, label: "True", color: "text-signal", bg: "bg-signal/8", border: "border-signal/15", icon: "✓" },
  { key: "false_claims" as const, label: "False", color: "text-danger", bg: "bg-danger/8", border: "border-danger/15", icon: "✗" },
  { key: "partially_true_claims" as const, label: "Partial", color: "text-partial", bg: "bg-partial/8", border: "border-partial/15", icon: "◑" },
  { key: "misleading_claims" as const, label: "Misleading", color: "text-caution", bg: "bg-caution/8", border: "border-caution/15", icon: "⚠" },
  { key: "unverifiable_claims" as const, label: "Unverifiable", color: "text-ghost", bg: "bg-wire/15", border: "border-wire/30", icon: "?" },
];

export default function StatsCard({ stats }: StatsCardProps) {
  return (
    <div className="space-y-4">
      {/* Verdict counts */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
        {VERDICT_ITEMS.map(({ key, label, color, bg, border, icon }) => (
          <div
            key={key}
            className={`${bg} border ${border} rounded-xl p-3 text-center transition-all hover:scale-[1.02]`}
          >
            <p className={`font-display text-2xl font-bold ${color}`}>{stats[key]}</p>
            <p className="font-mono text-[10px] text-ghost mt-0.5 flex items-center justify-center gap-1">
              <span className={`${color} text-[10px]`}>{icon}</span>
              {label}
            </p>
          </div>
        ))}
      </div>

      {/* Quality metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        <div className="glass-card-inner p-3 text-center">
          <p className="font-display text-lg font-bold text-accent">{stats.avg_source_reliability.toFixed(1)}<span className="text-xs text-ghost/40">/5</span></p>
          <p className="font-mono text-[10px] text-ghost mt-0.5">Source Quality</p>
        </div>
        <div className="glass-card-inner p-3 text-center">
          <p className="font-display text-lg font-bold text-accent">{stats.avg_source_count.toFixed(1)}</p>
          <p className="font-mono text-[10px] text-ghost mt-0.5">Avg Sources</p>
        </div>
        <div className="glass-card-inner p-3 text-center">
          <p className="font-display text-lg font-bold text-signal">{stats.claims_with_primary_sources}</p>
          <p className="font-mono text-[10px] text-ghost mt-0.5">Primary Sources</p>
        </div>
        <div className="glass-card-inner p-3 text-center">
          <p className="font-display text-lg font-bold text-caution">{stats.claims_with_absolutist_language}</p>
          <p className="font-mono text-[10px] text-ghost mt-0.5">Language Flags</p>
        </div>
      </div>

      {/* Category breakdown */}
      {stats.category_breakdown && Object.keys(stats.category_breakdown).length > 0 && (
        <div className="glass-card-inner p-3">
          <p className="font-mono text-[10px] text-ghost/50 mb-2 tracking-wider uppercase">Claim Categories</p>
          <div className="flex flex-wrap gap-2">
            {Object.entries(stats.category_breakdown).map(([cat, count]) => (
              <span key={cat} className={`font-mono text-[10px] px-2 py-1 rounded-md cat-${cat}`}>
                {cat.replace("_", " ")} ({count})
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
