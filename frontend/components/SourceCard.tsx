import { Source } from "@/types";
import { sourceTypeLabel, reliabilityLabel, authorityBadgeColor } from "@/services/api";

interface SourceCardProps {
  source: Source;
}

const SOURCE_ICONS: Record<string, string> = {
  wikipedia: "📖",
  pubmed: "🧬",
  semantic_scholar: "🎓",
  web: "🌐",
  news: "📰",
  fact_checker: "✅",
  government: "🏛️",
};

const RELIABILITY_DOTS = (score: number | null) => {
  const s = score || 0;
  return Array(5).fill(0).map((_, i) => i < s);
};

export default function SourceCard({ source }: SourceCardProps) {
  const authColor = authorityBadgeColor(source.authority_level);
  const reliabilityDots = RELIABILITY_DOTS(source.reliability_score);
  const icon = SOURCE_ICONS[source.source_type || "web"] || "🔗";

  return (
    <div className="glass-card-inner p-3 space-y-2 hover:border-wire-light/50 transition-all group">
      {/* Header */}
      <div className="flex items-start gap-2">
        <span className="text-sm flex-shrink-0 mt-0.5">{icon}</span>
        <div className="flex-1 min-w-0">
          <p className="text-xs text-chalk font-medium leading-snug line-clamp-2 group-hover:text-pure transition-colors">
            {source.title || "Untitled Source"}
          </p>
        </div>
      </div>

      {/* Badges row */}
      <div className="flex items-center gap-1.5 flex-wrap">
        <span className="font-mono text-[9px] text-ghost bg-wire/30 px-1.5 py-0.5 rounded">
          {sourceTypeLabel(source.source_type)}
        </span>

        {source.authority_level && (
          <span className={`font-mono text-[9px] border px-1.5 py-0.5 rounded ${authColor}`}>
            {source.authority_level}
          </span>
        )}

        {/* Reliability dots */}
        {source.reliability_score && (
          <span className="flex items-center gap-0.5 ml-1" title={`Reliability: ${reliabilityLabel(source.reliability_score)}`}>
            {reliabilityDots.map((filled, i) => (
              <span
                key={i}
                className={`w-1 h-1 rounded-full ${filled ? "bg-accent" : "bg-wire/40"}`}
              />
            ))}
            <span className="font-mono text-[8px] text-ghost/40 ml-1">{source.reliability_score}/5</span>
          </span>
        )}
      </div>

      {/* Snippet */}
      {source.snippet && (
        <p className="text-[11px] text-ghost/60 leading-relaxed line-clamp-2">{source.snippet}</p>
      )}

      {/* URL */}
      {source.url && (
        <a
          href={source.url}
          target="_blank"
          rel="noopener noreferrer"
          className="font-mono text-[10px] text-accent/50 hover:text-accent transition-colors truncate block"
        >
          {source.url}
        </a>
      )}
    </div>
  );
}
