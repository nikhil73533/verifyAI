"use client";

import { useState, useEffect, useRef } from "react";
import {
  isLoggedIn, login, register, logout, getProfile,
  uploadEvidence, getProgress, getResults,
  extractClaims, verifyClaims, getSessionClaims, selectClaims
} from "@/services/api";
import type { ChatMessage, Conversation, ConversationDetail, UserProfile, ResultsResponse } from "@/types";
import type { ExtractedClaim, VerificationResult } from "@/types/claims";

// ShadCN & Custom components
import { ThreePanelLayout } from "@/components/layout/ThreePanelLayout";
import { ClaimsPanel } from "@/components/claims-panel/ClaimsPanel";
import { VerificationResults } from "@/components/verification/VerificationResults";
import { ContextPanel } from "@/components/context-panel/ContextPanel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

// Auth Modal
function AuthModal({ onAuth }: { onAuth: () => void }) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (isLogin) {
        await login(email, password);
      } else {
        await register(email, password, displayName || undefined);
        await login(email, password);
      }
      onAuth();
    } catch (err: any) {
      setError(err.message || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-overlay">
      <div className="auth-modal bg-card border border-border p-6 rounded-lg max-w-sm w-full mx-4 shadow-2xl">
        <div style={{ textAlign: "center", marginBottom: 24 }}>
          <div className="logo-icon bg-primary text-primary-foreground font-bold" style={{ margin: "0 auto 12px", width: 48, height: 48, fontSize: 20, borderRadius: 14, display: "flex", alignItems: "center", justifyContent: "center" }}>✓</div>
          <h2 className="text-xl font-bold">{isLogin ? "Welcome back" : "Create account"}</h2>
          <p className="text-sm text-muted-foreground mt-1">{isLogin ? "Sign in to your VerifyAI account" : "Start fact-checking with VerifyAI"}</p>
        </div>
        {error && <div className="auth-error text-destructive bg-destructive/10 text-xs p-3 rounded mb-4 border border-destructive/20">{error}</div>}
        <form className="auth-form flex flex-col gap-4" onSubmit={handleSubmit}>
          {!isLogin && (
            <div className="form-group flex flex-col gap-1.5">
              <label className="text-xs font-semibold text-foreground">Display Name</label>
              <Input type="text" placeholder="Your name" value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
            </div>
          )}
          <div className="form-group flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-foreground">Email</label>
            <Input type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div className="form-group flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-foreground">Password</label>
            <Input type="password" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
          </div>
          <Button type="submit" className="w-full mt-2" disabled={loading}>
            {loading ? "Please wait..." : isLogin ? "Sign In" : "Create Account"}
          </Button>
        </form>
        <div className="auth-switch text-xs text-center text-muted-foreground mt-4">
          {isLogin ? "Don't have an account? " : "Already have an account? "}
          <button onClick={() => { setIsLogin(!isLogin); setError(""); }} className="text-primary hover:underline font-semibold">{isLogin ? "Sign up" : "Sign in"}</button>
        </div>
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  const [authenticated, setAuthenticated] = useState(false);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [inputValue, setInputValue] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  // Claims state
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [claims, setClaims] = useState<ExtractedClaim[]>([]);
  const [selectedClaimIds, setSelectedClaimIds] = useState<string[]>([]);
  const [verificationResults, setVerificationResults] = useState<VerificationResult[]>([]);
  const [selectedClaimText, setSelectedClaimText] = useState<string | null>(null);
  const [activeRagContext, setActiveRagContext] = useState<any[]>([]);

  // Sessions and UI state
  const [sessions, setSessions] = useState<Array<{ id: string; source: string; count: number }>>([]);
  const [extracting, setExtracting] = useState(false);
  const [verifying, setVerifying] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  // Auth check
  useEffect(() => {
    if (isLoggedIn()) {
      getProfile()
        .then((p) => {
          setUser(p);
          setAuthenticated(true);
        })
        .catch(() => {
          logout();
        })
        .finally(() => setAuthChecked(true));
    } else {
      setAuthChecked(true);
    }
  }, []);

  // Load previous workspace sessions if any
  useEffect(() => {
    if (authenticated) {
      // LocalStorage or temporary local list for UI sidebar
      const stored = localStorage.getItem("verifyai_sessions");
      if (stored) {
        try { setSessions(JSON.parse(stored)); } catch (e) {}
      }
    }
  }, [authenticated]);

  const handleAuth = () => {
    getProfile().then((p) => {
      setUser(p);
      setAuthenticated(true);
    });
  };

  const handleLogout = () => {
    logout();
    setAuthenticated(false);
    setUser(null);
    handleNewSession();
  };

  const handleNewSession = () => {
    setSessionId(null);
    setClaims([]);
    setSelectedClaimIds([]);
    setVerificationResults([]);
    setSelectedClaimText(null);
    setActiveRagContext([]);
    setInputValue("");
  };

  // Perform claim extraction
  const handleExtract = async (text: string, sourceName: string = "Direct input") => {
    if (!text.trim() || extracting) return;
    setExtracting(true);
    try {
      const res = await extractClaims(text, sourceName, sessionId || undefined);
      setSessionId(res.session_id);
      setClaims(res.claims);
      setSelectedClaimIds(res.claims.map((c: any) => c.id)); // Select all by default
      setVerificationResults([]);
      setSelectedClaimText(null);
      setActiveRagContext([]);

      // Save to sessions list
      const newSession = {
        id: res.session_id,
        source: sourceName,
        count: res.total,
      };
      setSessions((prev) => {
        const filtered = prev.filter((s) => s.id !== res.session_id);
        const updated = [newSession, ...filtered].slice(0, 10);
        localStorage.setItem("verifyai_sessions", JSON.stringify(updated));
        return updated;
      });
    } catch (e: any) {
      alert(e.message || "Failed to extract claims");
    } finally {
      setExtracting(false);
    }
  };

  // Perform claim verification on demand
  const handleVerify = async () => {
    if (!sessionId || selectedClaimIds.length === 0 || verifying) return;
    setVerifying(true);
    try {
      const res = await verifyClaims(selectedClaimIds, sessionId, true);
      setVerificationResults(res.results);

      // Mark claims as verified in Left Panel
      setClaims((prev) =>
        prev.map((c) =>
          selectedClaimIds.includes(c.id) ? { ...c, status: "verified" } : c
        )
      );
    } catch (e: any) {
      alert(e.message || "Failed to verify claims");
    } finally {
      setVerifying(false);
    }
  };

  // Select verified claim to view its semantic retrieved context
  const handleSelectVerifiedClaim = (claimText: string) => {
    setSelectedClaimText(claimText);
    const matchedResult = verificationResults.find((r) => r.claim_text === claimText);
    if (matchedResult && matchedResult.rag_context) {
      setActiveRagContext(matchedResult.rag_context);
    } else {
      setActiveRagContext([]);
    }
  };

  // Handle document upload
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setExtracting(true);
    try {
      const res = await uploadEvidence(file);
      if (res.extracted_text) {
        await handleExtract(res.extracted_text, `Uploaded document: ${file.name}`);
      } else {
        alert("Could not extract text content from document.");
      }
    } catch (err: any) {
      alert(err.message || "Upload failed");
    } finally {
      setExtracting(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleSessionSelect = async (sid: string) => {
    try {
      const res = await getSessionClaims(sid);
      setSessionId(res.session_id);
      setClaims(res.claims);
      setSelectedClaimIds(res.selected_ids || []);
      setVerificationResults([]);
      setSelectedClaimText(null);
      setActiveRagContext([]);
    } catch (e) {
      // If session expired in working memory, remove from UI session list
      setSessions((prev) => {
        const updated = prev.filter((s) => s.id !== sid);
        localStorage.setItem("verifyai_sessions", JSON.stringify(updated));
        return updated;
      });
      alert("Session context expired or not found.");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleExtract(inputValue, "Direct Text Input");
      setInputValue("");
    }
  };

  if (!authChecked) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          <span className="text-sm font-semibold text-muted-foreground">Initializing Workspace...</span>
        </div>
      </div>
    );
  }

  if (!authenticated) return <AuthModal onAuth={handleAuth} />;

  const filteredSessions = searchQuery
    ? sessions.filter((s) => s.source.toLowerCase().includes(searchQuery.toLowerCase()))
    : sessions;

  return (
    <div className="app-layout flex h-screen w-screen overflow-hidden bg-background font-sans text-foreground">
      {/* Sidebar: Navigation & Session History */}
      <aside className="sidebar w-[240px] shrink-0 border-r border-border bg-card flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-border flex items-center gap-2">
          <div className="logo-icon bg-primary text-primary-foreground font-bold h-7 w-7 rounded flex items-center justify-center text-sm">✓</div>
          <div className="logo-text font-bold text-base tracking-tight">Verify<span className="text-primary">AI</span></div>
        </div>

        {/* New Session Button */}
        <button
          onClick={handleNewSession}
          className="new-chat-btn mx-4 mt-4 py-2 px-3 bg-primary text-primary-foreground font-semibold rounded-md text-xs hover:bg-primary/95 transition-colors shadow flex items-center justify-center gap-1.5"
        >
          <span>+</span> New Extraction Session
        </button>

        {/* Search */}
        <div className="px-4 mt-3">
          <Input
            placeholder="Search past sources..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="h-8 text-xs bg-muted/40"
          />
        </div>

        {/* Session List */}
        <div className="flex-1 overflow-y-auto px-2 py-3 flex flex-col gap-1">
          {filteredSessions.length === 0 ? (
            <div className="text-center text-xs text-muted-foreground/60 py-8">
              No sessions yet
            </div>
          ) : (
            filteredSessions.map((s) => (
              <button
                key={s.id}
                onClick={() => handleSessionSelect(s.id)}
                className={`w-full text-left px-3 py-2 rounded-md transition-colors text-xs flex flex-col gap-0.5 hover:bg-muted/45 ${
                  sessionId === s.id ? "bg-muted/75 font-semibold text-foreground border-l-2 border-primary" : "text-muted-foreground"
                }`}
              >
                <span className="truncate max-w-[190px]">{s.source}</span>
                <span className="text-[10px] text-muted-foreground/80">{s.count} claims extracted</span>
              </button>
            ))
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-border bg-muted/10 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2 truncate max-w-[150px]">
            <div className="user-avatar bg-primary/20 text-primary font-bold h-7 w-7 rounded-full flex items-center justify-center text-xs">
              {user?.display_name?.[0]?.toUpperCase() || user?.email?.[0]?.toUpperCase() || "U"}
            </div>
            <div className="flex flex-col min-w-0">
              <span className="font-semibold truncate">{user?.display_name || "User"}</span>
              <span className="text-[10px] text-muted-foreground truncate">{user?.email}</span>
            </div>
          </div>
          <Button variant="ghost" size="icon" className="h-7 w-7 rounded-full hover:bg-destructive/10 hover:text-destructive" onClick={handleLogout} title="Sign out">
            ⇥
          </Button>
        </div>
      </aside>

      {/* Main Workspace Area */}
      <div className="flex-1 h-full overflow-hidden flex flex-col">
        {claims.length === 0 ? (
          /* Empty/Welcome Ingestion State */
          <div className="flex-1 flex flex-col items-center justify-center max-w-2xl mx-auto px-6 text-center select-none">
            <div className="text-4xl mb-4">🔍</div>
            <h1 className="text-2xl font-bold tracking-tight mb-2">Claim Extraction & Verification Workspace</h1>
            <p className="text-sm text-muted-foreground mb-8">
              VerifyAI allows you to extract factual claims from any document or text immediately, and execute multi-source verification on demand.
            </p>

            {/* Suggestions */}
            <div className="grid grid-cols-2 gap-3 w-full mb-6 text-left">
              <button
                onClick={() => setInputValue("Is it true that global temperature anomalies reached record highs in 2025?")}
                className="p-3 bg-muted/30 hover:bg-muted/65 transition-colors border border-border/40 rounded-lg text-xs flex flex-col gap-1"
              >
                <span className="font-bold text-foreground flex items-center gap-1">🌱 Climate</span>
                <span className="text-muted-foreground font-medium">Verify global temperature anomaly claims</span>
              </button>
              <button
                onClick={() => setInputValue("Research the claim that the legal authority of the Supreme Court has been challenged by recent federal legislation.")}
                className="p-3 bg-muted/30 hover:bg-muted/65 transition-colors border border-border/40 rounded-lg text-xs flex flex-col gap-1"
              >
                <span className="font-bold text-foreground flex items-center gap-1">⚖️ Law</span>
                <span className="text-muted-foreground font-medium">Analyze Supreme Court legal authority</span>
              </button>
            </div>

            {/* Ingestion Box */}
            <div className="w-full flex flex-col gap-3 p-4 bg-card border border-border rounded-xl shadow-lg">
              <textarea
                placeholder="Paste document text here, or select a file below..."
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={handleKeyDown}
                rows={3}
                disabled={extracting}
                className="w-full bg-background border border-border rounded-lg p-3 text-xs placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary disabled:opacity-50"
              />

              <div className="flex items-center justify-between gap-3 border-t border-border pt-3">
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileUpload}
                  accept=".txt,.pdf,.html,.htm,.md,.markdown"
                  className="hidden"
                />
                <Button
                  variant="outline"
                  size="sm"
                  className="h-8 text-xs font-semibold"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={extracting}
                >
                  📎 Upload PDF, TXT, HTML, MD
                </Button>

                <Button
                  size="sm"
                  className="h-8 text-xs font-bold px-4"
                  onClick={() => {
                    handleExtract(inputValue, "Direct Text Input");
                    setInputValue("");
                  }}
                  disabled={!inputValue.trim() || extracting}
                >
                  {extracting ? "Extracting..." : "Extract Claims"}
                </Button>
              </div>
            </div>
          </div>
        ) : (
          /* Three Panel Fact-Checking Workspace */
          <ThreePanelLayout
            leftPanel={
              <ClaimsPanel
                claims={claims}
                selectedClaimIds={selectedClaimIds}
                onSelectionChange={setSelectedClaimIds}
                onVerify={handleVerify}
                verifying={verifying}
              />
            }
            centerPanel={
              <VerificationResults
                results={verificationResults}
                verifying={verifying}
                onSelectClaim={handleSelectVerifiedClaim}
              />
            }
            rightPanel={
              <ContextPanel
                selectedClaimText={selectedClaimText}
                ragContext={activeRagContext}
                loading={false}
              />
            }
            showRightPanel={true}
          />
        )}
      </div>
    </div>
  );
}
