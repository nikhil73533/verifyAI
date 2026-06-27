"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import {
  isLoggedIn, login, register, logout, getProfile,
  sendMessage, listConversations, getConversation, deleteConversation,
  renameConversation, getProgress, getResults, uploadEvidence,
  verdictColor, verdictClass, verdictIcon, categoryIcon, categoryLabel, priorityLabel
} from "@/services/api";
import type { ChatMessage, Conversation, ConversationDetail, UserProfile, ResultsResponse } from "@/types";
import type { ProgressData } from "@/services/api";
import type { Claim } from "@/types";

// Import Results Dashboard components
import TrustScore from "@/components/TrustScore";
import StatsCard from "@/components/StatsCard";
import Timeline from "@/components/Timeline";
import ClaimCard from "@/components/ClaimCard";
import MethodologyCard from "@/components/MethodologyCard";

// Custom UI components
import { Button, Input, Badge, Card } from "@/components/CustomUI";
import { Check, X, Plus, Search, MessageSquare, Trash2, LogOut, Paperclip, Send, AlertCircle, PlayCircle, FileText, CheckCircle2, AlertTriangle, HelpCircle, User, Loader2, Link as LinkIcon, Menu, Folder } from "lucide-react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// ─── Auth Modal Component ─────────────────────────────────────────────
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
          <div className="logo-icon bg-primary text-primary-foreground font-bold" style={{ margin: "0 auto 12px", width: 48, height: 48, fontSize: 20, borderRadius: 14, display: "flex", alignItems: "center", justifyContent: "center" }}><Check className="w-5 h-5" /></div>
          <h2 className="text-xl font-bold text-foreground">{isLogin ? "Welcome back" : "Create account"}</h2>
          <p className="text-sm text-muted-foreground mt-1">{isLogin ? "Sign in to your VerifyAI account" : "Start fact-checking with VerifyAI"}</p>
        </div>
        {error && <div className="auth-error text-destructive bg-destructive/10 text-xs p-3 rounded mb-4 border border-destructive/20">{error}</div>}
        <form className="auth-form flex flex-col gap-4" onSubmit={handleSubmit}>
          {!isLogin && (
            <div className="form-group flex flex-col gap-1.5">
              <label className="text-xs font-semibold text-foreground">Display Name</label>
              <Input type="text" placeholder="Your name" value={displayName} onChange={(e) => setDisplayName(e.target.value)} className="bg-surface border-border text-foreground placeholder:text-muted-foreground" />
            </div>
          )}
          <div className="form-group flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-foreground">Email</label>
            <Input type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} required className="bg-surface border-border text-foreground placeholder:text-muted-foreground" />
          </div>
          <div className="form-group flex flex-col gap-1.5">
            <label className="text-xs font-semibold text-foreground">Password</label>
            <Input type="password" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} className="bg-surface border-border text-foreground placeholder:text-muted-foreground" />
          </div>
          <Button type="submit" className="w-full mt-2 bg-primary hover:bg-primary text-white font-bold" disabled={loading}>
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

// ─── Results Dashboard Inside Chat Component ───────────────────────────
function ResultsDashboard({ jobId }: { jobId: string }) {
  const [data, setData] = useState<ResultsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [verdictFilter, setVerdictFilter] = useState("All");

  useEffect(() => {
    getResults(jobId)
      .then((res) => {
        setData(res);
        setLoading(false);
      })
      .catch((e) => {
        setError(e.message || "Failed to load results");
        setLoading(false);
      });
  }, [jobId]);

  if (loading) {
    return (
      <div className="glass-card p-6 flex flex-col items-center justify-center gap-3">
        <div className="w-6 h-6 border-2 border-primary border-t-transparent animate-spin rounded-full animate-spin" />
        <span className="text-xs text-text-secondary font-mono">Loading verification dashboard...</span>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="glass-card p-4 border-red-500/20 bg-red-500/5 text-red-400 text-xs">
        Failed to fetch analysis dashboard: {error || "No data"}
      </div>
    );
  }

  const { video_info, trust_score, claims, stats, methodology_summary } = data;

  const VERDICT_FILTERS = ["All", "True", "False", "Partially True", "Misleading", "Unverifiable"];
  const filteredClaims = verdictFilter === "All" ? (claims || []) : (claims || []).filter((c) => c.verdict === verdictFilter);

  return (
    <div className="results-dashboard w-full space-y-5 mt-4 text-left">
      {/* Video Details & Trust Score */}
      <div className="glass-card p-5 flex flex-col md:flex-row gap-5 items-start md:items-center bg-surface/60 border border-border rounded-xl">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1.5">
            <span className="font-mono text-[9px] text-primary-foreground/80 bg-primary/10 border border-primary/20 px-2 py-0.5 rounded">ANALYZED VIDEO</span>
            {claims != null && <span className="font-mono text-[9px] text-success bg-success/10 border border-success/20 px-2 py-0.5 rounded">{claims.length} claims extracted</span>}
          </div>
          <h4 className="text-md font-bold text-foreground leading-tight truncate">{video_info?.title || "YouTube Video"}</h4>
          {video_info?.channel && <p className="text-xs text-text-secondary font-medium">{video_info.channel}</p>}
        </div>
        <div className="flex-shrink-0">
          <TrustScore score={trust_score ?? 0} />
        </div>
      </div>

      {/* Stats Cards */}
      {stats && <StatsCard stats={stats} />}

      {/* Methodology Section */}
      <MethodologyCard summary={methodology_summary} />

      {/* Timeline Section */}
      <Timeline claims={claims || []} videoDuration={video_info?.duration || 0} />

      {/* Claim Cards List */}
      <div className="space-y-3">
        <div className="flex items-center justify-between border-b border-border pb-2">
          <h4 className="text-sm font-bold text-foreground flex items-center gap-1.5">
            <span><FileText className="w-4 h-4" /></span> Verified Claims ({(filteredClaims || []).length} of {(claims || []).length})
          </h4>
          <div className="flex gap-1.5 flex-wrap">
            {VERDICT_FILTERS.map((f) => (
              <button
                key={f}
                onClick={() => setVerdictFilter(f)}
                className={`font-mono text-[10px] px-2 py-1 rounded transition-colors ${verdictFilter === f
                  ? "bg-primary text-white font-semibold"
                  : "text-text-secondary bg-surface border-border hover:bg-slate-700"
                  }`}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-3 max-h-[400px] overflow-y-auto pr-1">
          {filteredClaims.map((claim, idx) => (
            <ClaimCard key={claim.id} claim={claim} index={idx} />
          ))}
          {filteredClaims.length === 0 && (
            <div className="text-center py-8 bg-surface/40 border border-border rounded-xl text-muted-foreground text-xs font-mono">
              No claims matching this filter.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Main Workspace & Chat Page Component ─────────────────────────────
export default function WorkspacePage() {
  const [authenticated, setAuthenticated] = useState(false);
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  // Chat/Conversation state
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [sending, setSending] = useState(false);

  // Upload/Extraction status
  const [uploading, setUploading] = useState(false);

  // Progress tracking state
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [activeProgress, setActiveProgress] = useState<ProgressData | null>(null);
  const [showProgressSidebar, setShowProgressSidebar] = useState(false);

  // Sidebar sorting states
  const [showArchived, setShowArchived] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auth check on mount
  useEffect(() => {
    if (isLoggedIn()) {
      getProfile()
        .then((p) => {
          setUser(p);
          setAuthenticated(true);
          loadConversationsList();
        })
        .catch(() => {
          logout();
        })
        .finally(() => setAuthChecked(true));
    } else {
      setAuthChecked(true);
    }
  }, []);

  // Fetch past conversations list
  const loadConversationsList = async () => {
    try {
      const list = await listConversations();
      setConversations(list);
    } catch (e) {
      console.error("Failed to load conversations list", e);
    }
  };

  // Scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeProgress]);

  // Load conversation detail when selected
  useEffect(() => {
    if (activeConvId) {
      getConversation(activeConvId)
        .then((detail) => {
          setMessages(detail.messages);
          // Check if there is an active job in the last assistant message
          const lastAssistant = [...detail.messages]
            .reverse()
            .find((m) => m.role === "assistant" && m.video_id);
          if (lastAssistant && lastAssistant.video_id) {
            // Check its progress to see if we should continue tracking
            getProgress(lastAssistant.video_id)
              .then((prog) => {
                if (prog.status === "PENDING" || prog.status === "PROCESSING") {
                  setActiveJobId(prog.job_id);
                  setActiveProgress(prog);
                  setShowProgressSidebar(true);
                }
              })
              .catch(() => { });
          } else {
            setActiveJobId(null);
            setActiveProgress(null);
            setShowProgressSidebar(false);
          }
        })
        .catch((e) => {
          alert("Failed to load conversation messages");
        });
    } else {
      setMessages([]);
      setActiveJobId(null);
      setActiveProgress(null);
      setShowProgressSidebar(false);
    }
  }, [activeConvId]);

  // Polling logic for background pipeline progress
  useEffect(() => {
    if (!activeJobId) return;

    const pollInterval = setInterval(async () => {
      try {
        const prog = await getProgress(activeJobId);
        setActiveProgress(prog);

        if (prog.status === "COMPLETED" || prog.status === "FAILED") {
          clearInterval(pollInterval);
          // Refresh conversation messages to load completed result layout
          if (activeConvId) {
            const detail = await getConversation(activeConvId);
            setMessages(detail.messages);
          }
          // After completion, keep the progress sidebar visible for feedback or let user close it
          if (prog.status === "COMPLETED") {
            // We can keep it or clear jobId so polling ends
            setActiveJobId(null);
          } else {
            setActiveJobId(null);
          }
          loadConversationsList();
        }
      } catch (e) {
        console.error("Progress polling error", e);
      }
    }, 2000);

    return () => clearInterval(pollInterval);
  }, [activeJobId, activeConvId]);

  const handleAuth = () => {
    getProfile().then((p) => {
      setUser(p);
      setAuthenticated(true);
      loadConversationsList();
    });
  };

  const handleLogout = () => {
    logout();
    setAuthenticated(false);
    setUser(null);
    setConversations([]);
    setActiveConvId(null);
    setMessages([]);
    setActiveJobId(null);
    setActiveProgress(null);
    setShowProgressSidebar(false);
  };

  const handleNewConversation = () => {
    setActiveConvId(null);
    setMessages([]);
    setInputValue("");
    setActiveJobId(null);
    setActiveProgress(null);
    setShowProgressSidebar(false);
  };

  // Send text message (chat or URL analysis)
  const handleSendMessage = async (textToSend?: string) => {
    const text = textToSend || inputValue;
    if (!text.trim() || sending) return;

    setSending(true);
    setInputValue("");

    try {
      // 1. Send the message
      const res = await sendMessage(text, activeConvId || undefined);

      // 2. Set active conversation ID if we started a new one
      if (!activeConvId) {
        setActiveConvId(res.conversation_id);
      }

      // 3. Update the messages in UI
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);

      // 4. If YouTube analysis was triggered, start progress tracking
      if (res.analysis_job_id) {
        setActiveJobId(res.analysis_job_id);
        setShowProgressSidebar(true);
        // Set initial placeholder progress data
        setActiveProgress({
          job_id: res.analysis_job_id,
          status: "PENDING",
          progress_step: "fetching_transcript",
          progress_pct: 5,
          progress_detail: "Queueing job...",
          total_claims_extracted: null,
          claims_after_triage: null,
          trust_score: null,
          error_message: null
        });
      }

      // 5. Reload list to update titles/previews
      loadConversationsList();
    } catch (e: any) {
      alert(e.message || "Failed to send message");
    } finally {
      setSending(false);
    }
  };

  // Handle document upload
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || uploading) return;

    setUploading(true);
    try {
      const res = await uploadEvidence(file);
      if (res.extracted_text) {
        // Automatically send the extracted text to chat
        const promptText = `Please analyze the claims in the following uploaded document: "${file.name}"\n\nContent:\n${res.extracted_text}`;
        await handleSendMessage(promptText);
      } else {
        alert("Could not extract text content from document.");
      }
    } catch (err: any) {
      alert(err.message || "Upload failed");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleDeleteConversation = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this conversation?")) return;
    try {
      await deleteConversation(id);
      if (activeConvId === id) {
        handleNewConversation();
      }
      loadConversationsList();
    } catch (err: any) {
      alert(err.message || "Failed to delete");
    }
  };

  if (!authChecked) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3">
          <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent animate-spin" />
          <span className="text-sm font-semibold text-text-secondary font-mono">Initializing VerifyAI...</span>
        </div>
      </div>
    );
  }

  if (!authenticated) return <AuthModal onAuth={handleAuth} />;

  const filteredConversations = searchQuery
    ? conversations.filter((c) => c.title.toLowerCase().includes(searchQuery.toLowerCase()))
    : conversations;

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-background text-foreground">

      {/* ─── Sidebar: Navigation & Session History (Left) ─── */}
      <aside className="w-[280px] shrink-0 border-r border-border bg-surface/30 flex flex-col z-20 backdrop-blur-xl transition-all hidden md:flex">
        <div className="sidebar-header p-4 border-b border-border flex items-center justify-between">
          <div className="sidebar-logo flex items-center gap-2">
            <div className="logo-icon bg-gradient-to-br from-primary to-indigo-700 text-white font-bold h-7.5 w-7.5 rounded-lg flex items-center justify-center text-sm shadow-md"><Check className="w-5 h-5" /></div>
            <div className="logo-text font-bold text-base tracking-tight text-white">Verify<span className="text-primary">AI</span></div>
          </div>
        </div>

        {/* New Chat Button */}
        <button
          onClick={handleNewConversation}
          className="mx-4 mt-4 py-2.5 px-3 bg-primary hover:bg-primary/90 text-primary-foreground font-semibold rounded-lg text-sm shadow-sm flex items-center gap-2 transition-all bg-primary/90 hover:bg-primary border border-primary/30 text-violet-200 font-semibold rounded-lg text-xs hover:text-white transition-colors shadow flex items-center justify-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> <span>New Chat Session</span>
        </button>

        {/* Search */}
        <div className="px-4 mt-3">
          <Input
            placeholder="Search conversations..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="h-8 text-xs bg-surface/60 border-border text-foreground placeholder:text-muted-foreground focus-visible:ring-primary"
          />
        </div>

        {/* Conversations list & Files Folder */}
        <div className="flex-1 overflow-y-auto px-3 py-3 flex flex-col gap-1.5 scrollbar-thin">

          {/* Files Folder Section (Static Placeholder) */}
          <div className="mb-2">
            <div className="text-[10px] text-muted-foreground uppercase tracking-widest font-bold px-2 py-1 flex items-center gap-1.5">
              <Folder className="w-3 h-3" />
              <span>Files</span>
            </div>
            <div className="px-3 py-2 bg-surface/30 rounded-lg border border-border/50 text-[10px] text-muted-foreground font-mono italic">
              No files uploaded yet
            </div>
          </div>

          <div className="h-px bg-border my-1" />

          {/* Recent Conversations (<= 10 days) */}
          <div className="text-[10px] text-muted-foreground uppercase tracking-widest font-bold px-2 py-1">
            Recent
          </div>
          {filteredConversations.filter(c => {
            const diffDays = Math.ceil(Math.abs(new Date().getTime() - new Date(c.created_at).getTime()) / (1000 * 60 * 60 * 24));
            return diffDays <= 10;
          }).length === 0 ? (
            <div className="text-center text-xs text-muted-foreground py-4 font-mono">
              No recent conversations
            </div>
          ) : (
            filteredConversations.filter(c => {
              const diffDays = Math.ceil(Math.abs(new Date().getTime() - new Date(c.created_at).getTime()) / (1000 * 60 * 60 * 24));
              return diffDays <= 10;
            }).map((c) => (
              <div
                key={c.id}
                onClick={() => setActiveConvId(c.id)}
                className={`w-full text-left px-3 py-2.5 rounded-lg transition-all text-sm flex items-center justify-between group cursor-pointer ${activeConvId === c.id
                  ? "bg-surface border-border font-semibold text-white border-l-2 border-primary"
                  : "text-text-secondary hover:bg-surface"
                  }`}
              >
                <div className="flex flex-col min-w-0 flex-1">
                  <span className="truncate pr-2 text-foreground">{c.title || "New Conversation"}</span>
                  <span className="text-[10px] text-muted-foreground mt-0.5 font-mono">{c.message_count} message{c.message_count !== 1 ? "s" : ""}</span>
                </div>
                <button
                  onClick={(e) => handleDeleteConversation(c.id, e)}
                  className="conv-action-btn opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-red-400 transition-opacity p-1 rounded hover:bg-surface border-border"
                  title="Delete chat"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ))
          )}

          {/* Archived Conversations (> 10 days) */}
          {filteredConversations.filter(c => {
            const diffDays = Math.ceil(Math.abs(new Date().getTime() - new Date(c.created_at).getTime()) / (1000 * 60 * 60 * 24));
            return diffDays > 10;
          }).length > 0 && (
              <div className="mt-2">
                <button
                  onClick={() => setShowArchived(!showArchived)}
                  className="w-full text-left text-[10px] text-muted-foreground uppercase tracking-widest font-bold px-2 py-1.5 flex items-center justify-between hover:bg-surface/50 rounded transition-colors"
                >
                  <span>Archived</span>
                  <span className="text-[8px]">{showArchived ? "▼" : "▶"}</span>
                </button>
                {showArchived && (
                  <div className="flex flex-col gap-1.5 mt-1">
                    {filteredConversations.filter(c => {
                      const diffDays = Math.ceil(Math.abs(new Date().getTime() - new Date(c.created_at).getTime()) / (1000 * 60 * 60 * 24));
                      return diffDays > 10;
                    }).map((c) => (
                      <div
                        key={c.id}
                        onClick={() => setActiveConvId(c.id)}
                        className={`w-full text-left px-3 py-2.5 rounded-lg transition-all text-sm flex items-center justify-between group cursor-pointer ${activeConvId === c.id
                          ? "bg-surface border-border font-semibold text-white border-l-2 border-primary"
                          : "text-text-secondary hover:bg-surface"
                          }`}
                      >
                        <div className="flex flex-col min-w-0 flex-1">
                          <span className="truncate pr-2 text-foreground">{c.title || "New Conversation"}</span>
                          <span className="text-[10px] text-muted-foreground mt-0.5 font-mono">{c.message_count} message{c.message_count !== 1 ? "s" : ""}</span>
                        </div>
                        <button
                          onClick={(e) => handleDeleteConversation(c.id, e)}
                          className="conv-action-btn opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-red-400 transition-opacity p-1 rounded hover:bg-surface border-border"
                          title="Delete chat"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
        </div>

        {/* Profile / Logout Footer */}
        <div className="sidebar-footer p-4 border-t border-border bg-surface/30 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2 truncate max-w-[190px]">
            <div className="user-avatar bg-primary/20 text-primary-foreground/80 font-bold h-7.5 w-7.5 rounded-full flex items-center justify-center text-xs border border-primary/30">
              {user?.display_name?.[0]?.toUpperCase() || user?.email?.[0]?.toUpperCase() || "U"}
            </div>
            <div className="flex flex-col min-w-0">
              <span className="font-semibold text-foreground truncate">{user?.display_name || "User"}</span>
              <span className="text-[10px] text-text-secondary truncate">{user?.email}</span>
            </div>
          </div>
          <Button variant="ghost" size="icon" className="h-7 w-7 rounded-lg hover:bg-red-500/10 hover:text-red-400 text-muted-foreground" onClick={handleLogout} title="Sign out">
            <LogOut className="w-4 h-4" />
          </Button>
        </div>
      </aside>

      {/* ─── Collapsible Progress Side Panel (Left of Chat) ─── */}
      {activeProgress && showProgressSidebar && (
        <aside className="w-[300px] shrink-0 border-r border-border bg-surface flex flex-col p-4 animate-slide-right text-left">
          <div className="flex items-center justify-between border-b border-border pb-3 mb-4">
            <div>
              <h4 className="text-sm font-bold text-foreground">Live Verification Pipeline</h4>
              <p className="text-[10px] text-muted-foreground font-mono mt-0.5 truncate max-w-[210px]">Job: {activeProgress.job_id}</p>
            </div>
            <button
              onClick={() => setShowProgressSidebar(false)}
              className="text-muted-foreground hover:text-foreground text-xs p-1 hover:bg-surface border-border rounded font-bold"
              title="Close panel"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="space-y-5">
            {/* Progress bar */}
            <div className="space-y-2">
              <div className="flex justify-between items-center text-xs font-mono">
                <span className="text-text-secondary font-bold">Pipeline Progress</span>
                <span className="text-primary font-extrabold">{activeProgress.progress_pct}%</span>
              </div>
              <div className="h-2 bg-surface border border-border rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-primary/90 to-primary rounded-full transition-all duration-500 relative"
                  style={{ width: `${activeProgress.progress_pct}%` }}
                >
                  <div className="absolute inset-0 bg-[linear-gradient(90deg,transparent_30%,rgba(255,255,255,0.15)_50%,transparent_70%)] animate-shimmer bg-[length:200%_100%]" />
                </div>
              </div>
            </div>

            {/* Current Step Info */}
            <div className="bg-surface/40 border border-border rounded-xl p-3.5 space-y-1">
              <p className="font-mono text-[9px] text-primary uppercase tracking-widest">Active Step</p>
              <p className="text-xs font-bold text-foreground">{activeProgress.progress_step?.replace(/_/g, " ").toUpperCase()}</p>
              <p className="text-xs text-text-secondary leading-relaxed font-mono">{activeProgress.progress_detail}</p>
            </div>

            {/* Detailed Phase Checklist */}
            <div className="space-y-2">
              <p className="font-mono text-[9px] text-muted-foreground uppercase tracking-widest border-b border-border pb-1 mb-2">Execution Stages</p>
              {[
                { label: "1. Claim Identification & Triage", pct: 25, key: "claims_extracted" },
                { label: "2. Gathering & Verification", pct: 75, key: "verifying_claims" },
                { label: "3. Contextualization & Review", pct: 90, key: "peer_reviewing" },
                { label: "4. Scoring & Reporting", pct: 100, key: "scoring" },
              ].map((phase) => {
                const currentPct = activeProgress.progress_pct;
                const isCompleted = currentPct > phase.pct || activeProgress.status === "COMPLETED";
                const isActive = !isCompleted && currentPct >= (phase.pct - 25) && currentPct <= phase.pct;

                return (
                  <div
                    key={phase.label}
                    className={`flex items-center gap-2.5 py-2 px-3 rounded-lg border transition-all ${isActive ? "bg-violet-950/20 border-violet-850/50" : "border-transparent"
                      }`}
                  >
                    <span
                      className={`w-5 h-5 rounded-full flex items-center justify-center font-mono text-[10px] border flex-shrink-0 ${isCompleted
                        ? "bg-success/10 text-success border-success/20 font-bold"
                        : isActive
                          ? "bg-primary/10 text-primary border-primary/20 animate-pulse font-bold"
                          : "bg-surface/40 text-muted-foreground border-border"
                        }`}
                    >
                      {isCompleted ? <Check className="w-4 h-4" /> : isActive ? "▶" : "○"}
                    </span>
                    <span className={`text-xs ${isCompleted || isActive ? "text-foreground font-semibold" : "text-muted-foreground"}`}>
                      {phase.label}
                    </span>
                  </div>
                );
              })}
            </div>

            {activeProgress.error_message && (
              <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-3.5 text-xs text-red-400">
                <p className="font-bold">Execution Error</p>
                <p className="font-mono mt-1">{activeProgress.error_message}</p>
              </div>
            )}
          </div>
        </aside>
      )}

      {/* ─── Main Workspace Area (Right) ─── */}
      <div className="flex-1 h-full overflow-hidden flex flex-col relative flex-1 flex flex-col min-w-0">

        {/* Header toolbar */}
        <header className="h-14 border-b border-border flex items-center justify-between px-6 bg-background z-10 shrink-0">
          <div className="flex items-center gap-3">
            {/* If sidebar is collapsible or responsive */}
            <h2 className="text-sm font-bold text-foreground truncate max-w-[300px]">
              {activeConvId
                ? conversations.find((c) => c.id === activeConvId)?.title || "Chat Session"
                : "New Fact-Check"}
            </h2>
            {activeJobId && (
              <button
                onClick={() => setShowProgressSidebar(!showProgressSidebar)}
                className="bg-primary/20 hover:bg-primary/30 border border-primary/20 text-primary-foreground/80 text-[10px] font-mono font-bold px-2 py-0.5 rounded-full flex items-center gap-1.5 animate-pulse transition-colors"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                {showProgressSidebar ? "Hide Progress" : "Show Progress"}
              </button>
            )}
          </div>

          <div className="flex items-center gap-3">
            <span className="text-[10px] text-muted-foreground font-mono bg-surface/80 px-2.5 py-1 rounded-md border border-border">
              VerifyAI Engine v2.0
            </span>
          </div>
        </header>

        {/* Chat message area / Centered welcome */}
        <div className="flex-1 overflow-y-auto p-4 md:p-6 scroll-smooth">
          {messages.length === 0 ? (
            /* ─── Centered Input Welcome State ─── */
            <div className="flex-1 flex flex-col items-center justify-center p-8 animate-fade-in max-w-2xl mx-auto px-6 text-center select-none min-h-full justify-center flex flex-col">
              <div className="flex items-center justify-center rounded-2xl mx-auto bg-gradient-to-br from-primary/10 to-indigo-500/5 border border-primary/20 rounded-2xl w-16 h-16 flex items-center justify-center text-3xl mb-4"><Search className="w-8 h-8 text-primary" /></div>
              <h1 className="text-3xl font-extrabold text-foreground tracking-tight text-2xl font-extrabold text-white tracking-tight mb-2">Claim Extraction & Fact-Verification</h1>
              <p className="welcome-subtitle text-sm text-text-secondary mb-8 max-w-lg mx-auto">
                Paste a YouTube URL to extract & verify video claims, upload text files/PDFs as additional evidence, or ask questions directly.
              </p>

              {/* Suggestions */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 w-full mb-8 max-w-2xl mx-auto">
                <button
                  onClick={() => setInputValue("https://www.youtube.com/watch?v=dQw4w9WgXcQ")}
                  className="group p-4 bg-surface/50 hover:bg-surface border border-border rounded-2xl text-left transition-all hover:border-primary/50 shadow-sm hover:shadow-md p-3.5 bg-surface hover:bg-surface hover:bg-surface/80 border border-border rounded-xl text-left transition-all hover:scale-[1.01]"
                >
                  <p className="font-bold text-foreground text-xs flex items-center gap-1"><PlayCircle className="w-4 h-4 text-primary" /> YouTube Analysis</p>
                  <p className="text-text-secondary text-xs mt-1 leading-normal font-mono">Extract and verify claims from a video transcript.</p>
                </button>
                <button
                  onClick={() => setInputValue("Is it true that average global temperatures broke record anomalies in 2025?")}
                  className="group p-4 bg-surface/50 hover:bg-surface border border-border rounded-2xl text-left transition-all hover:border-primary/50 shadow-sm hover:shadow-md p-3.5 bg-surface hover:bg-surface hover:bg-surface/80 border border-border rounded-xl text-left transition-all hover:scale-[1.01]"
                >
                  <p className="font-bold text-foreground text-xs flex items-center gap-1"><Search className="w-4 h-4 text-primary" /> Direct Verification</p>
                  <p className="text-text-secondary text-xs mt-1 leading-normal font-mono">Ask if a specific statement is true using multi-source search.</p>
                </button>
              </div>

              {/* Centered text box */}
              <div className="w-full max-w-2xl mx-auto bg-surface/50 backdrop-blur-md border border-border rounded-2xl p-4 shadow-xl ring-1 ring-border w-full max-w-xl mx-auto bg-surface/50 border border-border rounded-2xl p-4 shadow-xl">
                <textarea
                  placeholder="Paste YouTube link or enter query to fact-check..."
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyDown={handleKeyDown}
                  rows={2}
                  disabled={sending}
                  className="w-full bg-surface border border-border rounded-xl p-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary/50 resize-none min-h-[50px] max-h-[120px] font-mono leading-relaxed"
                />

                <div className="flex items-center justify-between gap-3 border-t border-border pt-3 mt-2">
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
                    className="h-8 text-xs font-semibold text-text-secondary border-border hover:bg-surface border-border bg-surface/40"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={sending || uploading}
                  >
                    <Paperclip className="w-4 h-4 mr-1.5" /> Upload
                  </Button>

                  <Button
                    size="sm"
                    className="h-8 text-xs font-bold px-4 bg-primary hover:bg-primary text-white"
                    onClick={() => handleSendMessage()}
                    disabled={!inputValue.trim() || sending}
                  >
                    {sending ? "Sending..." : "Fact-Check"}
                  </Button>
                </div>
              </div>
            </div>
          ) : (
            /* ─── Chat Message Stream Layout ─── */
            <div className="max-w-3xl mx-auto flex flex-col gap-3 pt-6 pb-80 text-left">
              {messages.map((msg) => {
                const isUser = msg.role === "user";
                const isJobRunning = msg.video_id && activeJobId === msg.video_id;

                return (
                  <div
                    key={msg.id}
                    className={`flex gap-4 p-5 md:p-6 rounded-2xl border animate-fade-in ${isUser
                      ? "bg-transparent border-transparent"
                      : "bg-surface border-border shadow-md"
                      }`}
                  >
                    {/* Avatar */}
                    <div
                      className={`w-8 h-8 rounded-xl flex items-center justify-center font-bold text-sm flex-shrink-0 shadow-sm ring-1 ring-border/50 rounded-xl flex items-center justify-center font-bold text-sm flex-shrink-0 ${isUser
                        ? "bg-primary/10 text-primary border border-primary/20"
                        : "bg-gradient-to-br from-primary to-indigo-700 text-white shadow-md"
                        }`}
                    >
                      {isUser ? "U" : <Check className="w-5 h-5" />}
                    </div>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1.5">
                        <span className="font-mono text-[9px] text-muted-foreground font-bold uppercase tracking-wider">
                          {isUser ? "User" : "VerifyAI"}
                        </span>
                        <span className="font-mono text-[9px] text-muted-foreground">
                          {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>

                      {/* Text content card / wrapper */}
                      <div className="message-text text-sm text-foreground leading-relaxed font-mono whitespace-pre-wrap break-words markdown-body">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                      </div>

                      {/* Rendering Progress Bar inline if job is running */}
                      {isJobRunning && activeProgress && (
                        <div className="progress-container bg-surface/60 border border-border rounded-xl p-4 mt-3 max-w-xl text-left">
                          <div className="progress-header flex justify-between items-center mb-2 font-mono text-xs">
                            <span className="text-foreground font-bold flex items-center gap-1.5">
                              <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
                              Analyzing Video...
                            </span>
                            <span className="text-primary font-extrabold">{activeProgress.progress_pct}%</span>
                          </div>

                          <div className="progress-bar-bg w-full h-2 bg-background border border-border rounded-full overflow-hidden mb-2 relative">
                            <div
                              className="progress-bar-fill h-full bg-gradient-to-r from-primary/90 to-primary rounded-full transition-all duration-500"
                              style={{ width: `${activeProgress.progress_pct}%` }}
                            />
                          </div>

                          <p className="progress-detail text-xs text-text-secondary font-mono mt-1">
                            {activeProgress.progress_detail}
                          </p>
                        </div>
                      )}

                      {/* Rendering the results dashboard inline if video results are ready */}
                      {msg.video_id && !isJobRunning && (
                        <ResultsDashboard jobId={msg.video_id} />
                      )}
                    </div>
                  </div>
                );
              })}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Floating Input Area (Only visible when active chat has messages) */}
        {messages.length > 0 && (
          <div className="p-4 md:p-6 bg-gradient-to-t from-background via-background to-transparent absolute bottom-0 left-0 right-0 z-10 border-t border-border bg-background/90 backdrop-blur-md shrink-0">
            <div className="max-w-4xl mx-auto">
              <div className="flex items-end bg-surface border border-border rounded-2xl p-2 shadow-sm focus-within:border-primary focus-within:ring-1 focus-within:ring-primary transition-all bg-surface/50 border border-border rounded-xl p-2.5 flex items-center shadow-lg focus-within:border-primary/80 transition-colors">
                <textarea
                  placeholder="Ask a question or paste another YouTube URL..."
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyDown={handleKeyDown}
                  rows={1}
                  disabled={sending}
                  className="flex-1 bg-transparent border-none outline-none text-foreground placeholder:text-muted-foreground text-sm font-mono px-3 resize-none min-h-[22px] max-h-[120px] leading-relaxed"
                />

                <div className="input-actions flex items-center gap-1.5 pr-1.5 flex-shrink-0">
                  <input
                    type="file"
                    ref={fileInputRef}
                    onChange={handleFileUpload}
                    accept=".txt,.pdf,.html,.htm,.md,.markdown"
                    className="hidden"
                  />
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={sending || uploading}
                    className="upload-btn w-8 h-8 rounded-lg flex items-center justify-center text-muted-foreground hover:text-foreground hover:bg-surface border-border transition-colors"
                    title="Upload document evidence"
                  >
                    <Paperclip className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleSendMessage()}
                    disabled={!inputValue.trim() || sending}
                    className="send-btn w-8 h-8 bg-primary hover:bg-primary disabled:opacity-40 text-white rounded-lg flex items-center justify-center transition-all hover:scale-[1.02]"
                  >
                    <Send className="w-4 h-4 ml-0.5" />
                  </button>
                </div>
              </div>
              <p className="input-hint text-[10px] text-muted-foreground mt-2 font-mono text-center">
                VerifyAI can analyze YouTube URLs, extract factual claims, and verify them against live web databases.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
