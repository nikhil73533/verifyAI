"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getResults, categoryLabel } from "@/services/api";
import { ResultsResponse } from "@/types";
import TrustScore from "@/components/TrustScore";
import StatsCard from "@/components/StatsCard";
import Timeline from "@/components/Timeline";
import ClaimCard from "@/components/ClaimCard";
import MethodologyCard from "@/components/MethodologyCard";

export default function ResultsPage() {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<ResultsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("All");
  const [categoryFilter, setCategoryFilter] = useState<string>("All");

  useEffect(() => {
    if (!id) return;
    getResults(id)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [id]);

  if (error) {
    return (
      <main className="flex items-center justify-center min-h-[calc(100vh-56px)] p-8">
        <div className="max-w-md text-center space-y-4 glass-card p-8">
          <span className="text-4xl">⚠</span>
          <p className="font-mono text-xs text-danger tracking-wider">ERROR</p>
          <p className="text-chalk text-sm">{error}</p>
          <a href="/" className="inline-flex items-center gap-2 font-mono text-xs text-accent hover:underline">
            ← Try another URL
          </a>
        </div>
      </main>
    );
  }

  if (!data) {
    return (
      <main className="flex items-center justify-center min-h-[calc(100vh-56px)]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-accent border-t-transparent rounded-full animate-spin" />
          <p className="font-mono text-xs text-ghost">Loading results…</p>
        </div>
      </main>
    );
  }

  const { video_info, trust_score, claims, stats, methodology_summary } = data;

  const VERDICT_FILTERS = [
    "All",
    "True",
    "False",
    "Partially True",
    "Misleading",
    "Unverifiable",
  ];

  // Get unique categories from claims
  const categories = ["All", ...Array.from(new Set(claims.map((c) => c.category).filter(Boolean))) as string[]];

  let filtered = filter === "All" ? claims : claims.filter((c) => c.verdict === filter);
  if (categoryFilter !== "All") {
    filtered = filtered.filter((c) => c.category === categoryFilter);
  }

  return (
    <main className="max-w-5xl mx-auto px-4 py-10 space-y-8 animate-fade-in">
      {/* Video header */}
      <div className="glass-card p-6 flex flex-col sm:flex-row gap-6 items-start sm:items-center glow-indigo">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className="font-mono text-[10px] text-ghost/50 bg-wire/30 px-2 py-0.5 rounded">ANALYZED VIDEO</span>
            {video_info.total_claims_extracted && (
              <span className="font-mono text-[10px] text-accent bg-accent/10 px-2 py-0.5 rounded">
                {video_info.total_claims_extracted} claims found
              </span>
            )}
          </div>
          <h1 className="font-display text-xl font-bold text-chalk leading-tight mb-1.5">
            {video_info.title || "YouTube Video"}
          </h1>
          {video_info.channel && (
            <p className="text-sm text-ghost mb-1">{video_info.channel}</p>
          )}
          <a
            href={video_info.youtube_url}
            target="_blank"
            rel="noopener noreferrer"
            className="font-mono text-[11px] text-accent/50 hover:text-accent transition-colors"
          >
            {video_info.youtube_url}
          </a>
        </div>
        <TrustScore score={trust_score ?? 0} />
      </div>

      {/* Stats */}
      <StatsCard stats={stats} />

      {/* Methodology */}
      <MethodologyCard summary={methodology_summary} />

      {/* Timeline */}
      <Timeline claims={claims} videoDuration={video_info.duration} />

      {/* Claim list */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h2 className="font-display text-lg font-bold text-chalk flex items-center gap-2">
            <span className="w-6 h-6 rounded-md bg-accent/15 flex items-center justify-center text-accent text-xs">📋</span>
            Claims
            <span className="font-mono text-sm text-ghost font-normal">
              ({filtered.length} of {claims.length})
            </span>
          </h2>
        </div>

        {/* Verdict filter pills */}
        <div className="flex flex-wrap gap-1.5">
          {VERDICT_FILTERS.map((v) => (
            <button
              key={v}
              id={`filter-${v.toLowerCase().replace(/\s/g, "-")}`}
              onClick={() => setFilter(v)}
              className={`font-mono text-[11px] px-3 py-1.5 rounded-lg border transition-all ${
                filter === v
                  ? "bg-accent text-white border-accent shadow-lg shadow-accent/20"
                  : "text-ghost border-wire/40 hover:border-wire-light hover:text-mist"
              }`}
            >
              {v}
              {v !== "All" && (
                <span className="ml-1 text-[9px] opacity-60">
                  {v === "True" ? stats.true_claims : v === "False" ? stats.false_claims : v === "Partially True" ? stats.partially_true_claims : v === "Misleading" ? stats.misleading_claims : stats.unverifiable_claims}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Category filter */}
        {categories.length > 2 && (
          <div className="flex flex-wrap gap-1.5">
            <span className="font-mono text-[10px] text-ghost/40 self-center mr-1">Category:</span>
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategoryFilter(cat)}
                className={`font-mono text-[10px] px-2.5 py-1 rounded-md transition-all ${
                  categoryFilter === cat
                    ? `cat-${cat !== "All" ? cat : "general_fact"} border border-current/20`
                    : "text-ghost/50 hover:text-ghost border border-transparent"
                }`}
              >
                {cat === "All" ? "All Categories" : categoryLabel(cat)}
              </button>
            ))}
          </div>
        )}

        {/* Claim cards */}
        <div className="space-y-3">
          {filtered.map((claim, i) => (
            <ClaimCard key={claim.id} claim={claim} index={i} />
          ))}
          {filtered.length === 0 && (
            <div className="text-center py-16 glass-card">
              <span className="text-4xl mb-3 block">🔍</span>
              <p className="text-ghost font-mono text-sm">
                No claims matching &ldquo;{filter}&rdquo;{categoryFilter !== "All" ? ` in ${categoryLabel(categoryFilter)}` : ""}
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="flex justify-between items-center pt-4 border-t border-wire/20">
        <a href="/" className="font-mono text-xs text-accent hover:text-accent-bright transition-colors flex items-center gap-1.5">
          ← Analyze another video
        </a>
        <p className="font-mono text-[10px] text-ghost/30">
          Analyzed {new Date(video_info.created_at).toLocaleDateString()} · VerifyAI v2.0
        </p>
      </div>
    </main>
  );
}
