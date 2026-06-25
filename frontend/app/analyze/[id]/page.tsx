"use client";

import { useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { getStatus } from "@/services/api";
import { VideoStatus } from "@/types";

const PHASES = [
  { key: "PENDING", label: "Queued", desc: "Waiting in pipeline…", icon: "⏳" },
  { key: "PROCESSING", label: "Processing", desc: "Extracting & verifying claims…", icon: "⚡" },
  { key: "COMPLETED", label: "Complete", desc: "Analysis finished!", icon: "✅" },
];

const PROCESSING_MESSAGES = [
  { text: "Downloading transcript…", phase: "Phase 1" },
  { text: "Chunking text into segments…", phase: "Phase 1" },
  { text: "Extracting factual claims with Gemini AI…", phase: "Phase 1" },
  { text: "Categorizing claims by type…", phase: "Phase 1" },
  { text: "Prioritizing claims by impact…", phase: "Phase 1" },
  { text: "Searching Wikipedia for evidence…", phase: "Phase 2" },
  { text: "Querying PubMed for scientific data…", phase: "Phase 2" },
  { text: "Cross-referencing Semantic Scholar…", phase: "Phase 2" },
  { text: "Checking fact-checker databases…", phase: "Phase 2" },
  { text: "Searching news sources…", phase: "Phase 2" },
  { text: "Scoring source reliability…", phase: "Phase 2" },
  { text: "Applying 1-or-2 Rule verification…", phase: "Phase 2" },
  { text: "Verifying claims against evidence…", phase: "Phase 2" },
  { text: "Auditing language precision…", phase: "Phase 3" },
  { text: "Running peer review on high-priority claims…", phase: "Phase 3" },
  { text: "Checking for bias in verdicts…", phase: "Phase 3" },
  { text: "Computing multi-factor trust score…", phase: "Phase 4" },
  { text: "Generating methodology report…", phase: "Phase 4" },
  { text: "Finalizing results…", phase: "Phase 4" },
];

export default function AnalyzePage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [status, setStatus] = useState<VideoStatus>("PENDING");
  const [error, setError] = useState<string | null>(null);
  const [msgIndex, setMsgIndex] = useState(0);
  const [dots, setDots] = useState("");

  useEffect(() => {
    const interval = setInterval(() => {
      setMsgIndex((i) => (i + 1) % PROCESSING_MESSAGES.length);
    }, 2200);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const d = setInterval(() => setDots((p) => (p.length >= 3 ? "" : p + ".")), 400);
    return () => clearInterval(d);
  }, []);

  useEffect(() => {
    if (!id) return;
    const poll = setInterval(async () => {
      try {
        const res = await getStatus(id);
        setStatus(res.status);
        if (res.status === "COMPLETED") {
          clearInterval(poll);
          router.push(`/results/${id}`);
        } else if (res.status === "FAILED") {
          clearInterval(poll);
          setError(res.error_message || "Analysis failed.");
        }
      } catch (e) {
        // transient error — keep polling
      }
    }, 3000);
    return () => clearInterval(poll);
  }, [id, router]);

  const progressPct = status === "PENDING" ? 8 : status === "PROCESSING" ? 50 : 100;
  const currentMsg = PROCESSING_MESSAGES[msgIndex];

  return (
    <main className="flex flex-col items-center justify-center min-h-[calc(100vh-56px)] px-4 py-16 relative overflow-hidden">
      <div className="absolute top-1/3 left-1/3 w-80 h-80 bg-accent/5 rounded-full blur-3xl pointer-events-none animate-pulse-slow" />

      <div className="max-w-lg w-full space-y-8 relative z-10 animate-fade-in">
        {/* Header */}
        <div className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 bg-accent/10 border border-accent/20 rounded-full px-4 py-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" />
            <span className="font-mono text-[11px] text-accent tracking-wide">
              {status === "FAILED" ? "Analysis Failed" : "Analysis Running"}
            </span>
          </div>
          <h1 className="font-display text-3xl font-bold text-chalk">
            {status === "FAILED" ? "Something Went Wrong" : "Verifying Claims…"}
          </h1>
          <p className="font-mono text-[11px] text-ghost/40 break-all">Job ID: {id}</p>
        </div>

        {/* Progress */}
        {!error && (
          <div className="glass-card p-6 space-y-5 glow-indigo">
            {/* Progress bar */}
            <div className="space-y-2">
              <div className="flex justify-between font-mono text-[11px] text-ghost/60">
                <span>Progress</span>
                <span className="text-accent">{progressPct}%</span>
              </div>
              <div className="h-1.5 bg-wire/40 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-accent-dim to-accent rounded-full transition-all duration-1000"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>

            {/* Current activity */}
            <div className="bg-accent/5 border border-accent/15 rounded-xl px-4 py-3 min-h-[52px] flex flex-col justify-center">
              {status === "PROCESSING" ? (
                <>
                  <span className="font-mono text-[10px] text-accent/50 mb-0.5">{currentMsg.phase}</span>
                  <span className="font-mono text-xs text-accent/80">{currentMsg.text}{dots}</span>
                </>
              ) : status === "PENDING" ? (
                <span className="font-mono text-xs text-ghost">Queued{dots}</span>
              ) : (
                <span className="font-mono text-xs text-signal">✓ Complete!</span>
              )}
            </div>

            {/* Pipeline phases */}
            <div className="space-y-1.5">
              {PHASES.map((phase, i) => {
                const phaseOrder = ["PENDING", "PROCESSING", "COMPLETED"];
                const currentIdx = phaseOrder.indexOf(status);
                const stepIdx = phaseOrder.indexOf(phase.key);
                const done = stepIdx < currentIdx;
                const active = stepIdx === currentIdx;

                return (
                  <div
                    key={phase.key}
                    className={`flex items-center gap-3 py-2.5 px-3.5 rounded-xl transition-all ${
                      active ? "bg-accent/8 border border-accent/15" : "border border-transparent"
                    }`}
                  >
                    <span
                      className={`w-6 h-6 flex-shrink-0 rounded-lg flex items-center justify-center font-mono text-[11px] transition-all ${
                        done
                          ? "bg-signal/15 text-signal border border-signal/20"
                          : active
                          ? "bg-accent/15 text-accent border border-accent/20"
                          : "bg-wire/20 text-ghost/40 border border-wire/30"
                      }`}
                    >
                      {done ? "✓" : phase.icon}
                    </span>
                    <div className="flex-1">
                      <p className={`text-xs font-medium ${done || active ? "text-chalk" : "text-ghost/50"}`}>
                        {phase.label}
                      </p>
                      <p className="text-[11px] text-ghost/40">{phase.desc}</p>
                    </div>
                    {active && (
                      <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Error state */}
        {error && (
          <div className="glass-card p-6 space-y-4 border-danger/20 glow-red">
            <div className="flex items-center gap-2">
              <span className="text-danger text-lg">⚠</span>
              <span className="font-mono text-xs text-danger font-medium tracking-wider">ERROR</span>
            </div>
            <p className="text-chalk text-sm leading-relaxed">{error}</p>
            <a
              href="/"
              className="inline-flex items-center gap-2 font-mono text-xs text-accent border border-accent/30 px-4 py-2.5 rounded-xl hover:bg-accent/10 transition-all"
            >
              ← Try another URL
            </a>
          </div>
        )}

        <p className="text-center font-mono text-[10px] text-ghost/30">
          Auto-refreshes every 3 seconds
        </p>
      </div>
    </main>
  );
}
