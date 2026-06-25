"use client";

import { useState } from "react";
import { Claim } from "@/types";
import { formatTimestamp, verdictClass, verdictIcon, categoryLabel, categoryIcon, priorityLabel } from "@/services/api";
import SourceCard from "./SourceCard";

interface ClaimCardProps {
  claim: Claim;
  index: number;
}

const CONFIDENCE_COLOR = (c: number) =>
  c >= 80 ? "text-signal" : c >= 55 ? "text-caution" : "text-danger";

const PRIORITY_CLASS = (p: number) =>
  `priority-${Math.max(1, Math.min(5, p))}`;

export default function ClaimCard({ claim, index }: ClaimCardProps) {
  const [expanded, setExpanded] = useState(false);
  const vClass = verdictClass(claim.verdict);
  const icon = verdictIcon(claim.verdict);
  const conf = claim.confidence ?? 0;
  const priority = claim.priority ?? 3;

  return (
    <div
      className={`border rounded-2xl overflow-hidden transition-all animate-slide-up ${vClass}`}
      style={{ animationDelay: `${index * 50}ms` }}
    >
      {/* Header row */}
      <button
        id={`claim-toggle-${index}`}
        onClick={() => setExpanded((e) => !e)}
        className="w-full text-left p-4 flex items-start gap-3 hover:bg-white/[0.02] transition-colors"
      >
        {/* Verdict badge */}
        <span
          className={`font-mono text-sm flex-shrink-0 w-8 h-8 flex items-center justify-center border rounded-lg mt-0.5 ${vClass}`}
        >
          {icon}
        </span>

        <div className="flex-1 min-w-0 space-y-2">
          <p className="text-sm text-chalk leading-snug">{claim.claim_text}</p>

          {/* Meta badges row */}
          <div className="flex items-center gap-2 flex-wrap">
            {/* Verdict */}
            <span className={`font-mono text-[11px] font-bold ${vClass.split(" ")[0]}`}>
              {claim.verdict || "—"}
            </span>

            {/* Confidence */}
            <span className={`font-mono text-[11px] ${CONFIDENCE_COLOR(conf)}`}>
              {Math.round(conf)}%
            </span>

            {/* Category badge */}
            {claim.category && (
              <span className={`font-mono text-[10px] px-2 py-0.5 rounded-md cat-${claim.category}`}>
                {categoryIcon(claim.category)} {categoryLabel(claim.category)}
              </span>
            )}

            {/* Priority */}
            <span className={`font-mono text-[10px] px-2 py-0.5 rounded-md border ${PRIORITY_CLASS(priority)}`}>
              P{priority}
            </span>

            {/* Timestamp */}
            <span className="font-mono text-[10px] text-ghost/50">
              ⏱ {formatTimestamp(claim.timestamp)}
            </span>

            {/* Source count */}
            <span className="font-mono text-[10px] text-ghost/40">
              {claim.sources.length} source{claim.sources.length !== 1 ? "s" : ""}
            </span>

            {/* Absolutist language flag */}
            {claim.has_absolutist_language && (
              <span className="font-mono text-[10px] text-caution bg-caution/10 px-2 py-0.5 rounded-md border border-caution/20">
                ⚠ Absolutist
              </span>
            )}

            {/* Peer reviewed badge */}
            {claim.review_verdict && (
              <span className="font-mono text-[10px] text-partial bg-partial/10 px-2 py-0.5 rounded-md border border-partial/20">
                ✓ Reviewed
              </span>
            )}
          </div>
        </div>

        <span className="font-mono text-xs text-ghost/40 flex-shrink-0 mt-1 transition-transform duration-200" style={{ transform: expanded ? "rotate(180deg)" : "rotate(0)" }}>
          ▼
        </span>
      </button>

      {/* Expanded details */}
      {expanded && (
        <div className="border-t border-current/10 px-4 pb-5 pt-4 space-y-5 animate-fade-in">
          {/* Explanation */}
          {claim.explanation && (
            <div>
              <p className="font-mono text-[10px] text-ghost/50 mb-2 tracking-wider uppercase">Explanation</p>
              <p className="text-sm text-mist leading-relaxed">{claim.explanation}</p>
            </div>
          )}

          {/* Methodology */}
          {claim.methodology && (
            <div className="glass-card-inner p-3.5">
              <p className="font-mono text-[10px] text-ghost/50 mb-2 tracking-wider uppercase">Verification Methodology</p>
              <p className="text-xs text-ghost leading-relaxed">{claim.methodology}</p>
            </div>
          )}

          {/* Source Quality Summary */}
          {claim.source_quality_summary && (
            <div className="glass-card-inner p-3.5">
              <p className="font-mono text-[10px] text-ghost/50 mb-2 tracking-wider uppercase">Source Quality Assessment</p>
              <p className="text-xs text-ghost leading-relaxed">{claim.source_quality_summary}</p>
            </div>
          )}

          {/* Language Flags */}
          {claim.language_flags && claim.language_flags.length > 0 && (
            <div className="bg-caution/5 border border-caution/15 rounded-xl p-3.5">
              <p className="font-mono text-[10px] text-caution/70 mb-2 tracking-wider uppercase">⚠ Language Precision Flags</p>
              <ul className="space-y-1">
                {claim.language_flags.map((flag, i) => (
                  <li key={i} className="text-xs text-caution/80 flex items-start gap-2">
                    <span className="text-caution/50 mt-0.5">•</span>
                    {flag}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Suggested Correction */}
          {claim.suggested_correction && (
            <div className="bg-info/5 border border-info/15 rounded-xl p-3.5">
              <p className="font-mono text-[10px] text-info/70 mb-2 tracking-wider uppercase">✏ Suggested Correction</p>
              <p className="text-xs text-info/90 leading-relaxed">{claim.suggested_correction}</p>
            </div>
          )}

          {/* Peer Review */}
          {claim.review_verdict && (
            <div className="bg-partial/5 border border-partial/15 rounded-xl p-3.5">
              <p className="font-mono text-[10px] text-partial/70 mb-2 tracking-wider uppercase">⚖ Peer Review (Layer 2)</p>
              <div className="space-y-1.5">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs text-chalk">
                    Adjusted Verdict: <strong className={verdictClass(claim.review_verdict).split(" ")[0]}>{claim.review_verdict}</strong>
                  </span>
                  <span className="font-mono text-xs text-ghost">
                    ({Math.round(claim.review_confidence || 0)}% confidence)
                  </span>
                </div>
                {claim.review_notes && (
                  <p className="text-xs text-ghost leading-relaxed">{claim.review_notes}</p>
                )}
              </div>
            </div>
          )}

          {/* Check Approach */}
          {claim.check_approach && (
            <div>
              <p className="font-mono text-[10px] text-ghost/50 mb-1.5 tracking-wider uppercase">How to Verify</p>
              <p className="text-xs text-ghost italic">{claim.check_approach}</p>
            </div>
          )}

          {/* Sources */}
          {claim.sources.length > 0 && (
            <div>
              <p className="font-mono text-[10px] text-ghost/50 mb-2.5 tracking-wider uppercase">
                Evidence Sources ({claim.sources.length})
              </p>
              <div className="grid gap-2 sm:grid-cols-2">
                {claim.sources.map((src) => (
                  <SourceCard key={src.id} source={src} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
