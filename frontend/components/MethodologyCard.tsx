"use client";

import { useState } from "react";

interface MethodologyCardProps {
  summary: string | null;
}

export default function MethodologyCard({ summary }: MethodologyCardProps) {
  const [expanded, setExpanded] = useState(false);

  if (!summary) return null;

  return (
    <div className="glass-card overflow-hidden">
      <button
        id="methodology-toggle"
        onClick={() => setExpanded((e) => !e)}
        className="w-full text-left p-5 flex items-center gap-3 hover:bg-white/[0.02] transition-colors"
      >
        <div className="w-8 h-8 rounded-lg bg-partial/10 border border-partial/20 flex items-center justify-center flex-shrink-0">
          <span className="text-sm">📋</span>
        </div>
        <div className="flex-1">
          <p className="font-display text-sm font-bold text-chalk">Verification Methodology</p>
          <p className="font-mono text-[10px] text-ghost/50 mt-0.5">
            How this fact-check was conducted — Sources, rules, and transparency report
          </p>
        </div>
        <span className="font-mono text-xs text-ghost/40 flex-shrink-0 transition-transform duration-200" style={{ transform: expanded ? "rotate(180deg)" : "rotate(0)" }}>
          ▼
        </span>
      </button>

      {expanded && (
        <div className="border-t border-wire/30 px-5 pb-5 pt-4 space-y-4 animate-fade-in">
          <p className="text-sm text-mist leading-relaxed">{summary}</p>

          <div className="grid sm:grid-cols-2 gap-3">
            {[
              {
                title: "Claim Triage",
                desc: "Claims were categorized by type (statistical, historical, scientific, etc.) and prioritized by public impact on a 1-5 scale.",
                icon: "🔍",
              },
              {
                title: "Triad of Sources",
                desc: "Evidence was gathered from primary (government, official), expert (academic, peer-reviewed), and secondary (encyclopedias, news) sources.",
                icon: "📚",
              },
              {
                title: "1-or-2 Rule",
                desc: "Each claim required at least 1 authoritative primary source or 2+ independent secondary sources for a confident verdict.",
                icon: "✅",
              },
              {
                title: "Language Audit",
                desc: "Absolutist language (\"the largest\", \"the first\", \"never\") was flagged and claims were rewritten for precision where needed.",
                icon: "✏️",
              },
              {
                title: "Two-Layer Review",
                desc: "High-priority and borderline claims received independent peer review to check for bias and validate reasoning.",
                icon: "⚖️",
              },
              {
                title: "Transparent Sourcing",
                desc: "All evidence sources are linked and scored for reliability, allowing readers to verify our findings independently.",
                icon: "🔗",
              },
            ].map((item) => (
              <div key={item.title} className="glass-card-inner p-3 flex gap-2.5">
                <span className="text-base flex-shrink-0 mt-0.5">{item.icon}</span>
                <div>
                  <p className="text-xs text-chalk font-medium mb-0.5">{item.title}</p>
                  <p className="text-[11px] text-ghost/60 leading-relaxed">{item.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
