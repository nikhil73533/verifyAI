import {
  ResultsResponse, StatusResponse, AuthTokens, UserProfile,
  Conversation, ConversationDetail, ChatResponse
} from "@/types";

const BASE = "/api/v1";

// ─── Token Management ─────────────────────────────────────────────────
function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("refresh_token");
}

function setTokens(tokens: AuthTokens): void {
  localStorage.setItem("access_token", tokens.access_token);
  localStorage.setItem("refresh_token", tokens.refresh_token);
}

function clearTokens(): void {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

function authHeaders(): Record<string, string> {
  const token = getAccessToken();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  return headers;
}

// ─── Auth API ─────────────────────────────────────────────────────────
export async function register(email: string, password: string, displayName?: string): Promise<UserProfile> {
  const res = await fetch(`${BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, display_name: displayName }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Registration failed");
  }
  return res.json();
}

export async function login(email: string, password: string): Promise<AuthTokens> {
  const res = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Login failed");
  }
  const tokens: AuthTokens = await res.json();
  setTokens(tokens);
  return tokens;
}

export async function getProfile(): Promise<UserProfile> {
  const res = await fetch(`${BASE}/auth/me`, { headers: authHeaders() });
  if (!res.ok) throw new Error("Not authenticated");
  return res.json();
}

export function logout(): void { clearTokens(); }
export function isLoggedIn(): boolean { return !!getAccessToken(); }

// ─── Chat API ─────────────────────────────────────────────────────────
export async function sendMessage(content: string, conversationId?: string): Promise<ChatResponse> {
  const body: any = { content };
  if (conversationId) body.conversation_id = conversationId;
  const res = await fetch(`${BASE}/chat/send`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to send message");
  }
  return res.json();
}

export async function listConversations(): Promise<Conversation[]> {
  const res = await fetch(`${BASE}/chat/conversations`, { headers: authHeaders() });
  if (!res.ok) throw new Error("Failed to load conversations");
  return res.json();
}

export async function getConversation(id: string): Promise<ConversationDetail> {
  const res = await fetch(`${BASE}/chat/conversations/${id}`, { headers: authHeaders() });
  if (!res.ok) throw new Error("Conversation not found");
  return res.json();
}

export async function deleteConversation(id: string): Promise<void> {
  const res = await fetch(`${BASE}/chat/conversations/${id}`, {
    method: "DELETE", headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to delete conversation");
}

export async function renameConversation(id: string, title: string): Promise<Conversation> {
  const res = await fetch(`${BASE}/chat/conversations/${id}`, {
    method: "PATCH", headers: authHeaders(),
    body: JSON.stringify({ title }),
  });
  if (!res.ok) throw new Error("Failed to rename conversation");
  return res.json();
}

// ─── Progress & Results API ───────────────────────────────────────────
export interface ProgressData {
  job_id: string;
  status: string;
  progress_step: string | null;
  progress_pct: number;
  progress_detail: string | null;
  total_claims_extracted: number | null;
  claims_after_triage: number | null;
  trust_score: number | null;
  error_message: string | null;
}

export async function getProgress(jobId: string): Promise<ProgressData> {
  const res = await fetch(`${BASE}/progress/${jobId}`, { headers: authHeaders() });
  if (!res.ok) throw new Error("Failed to fetch progress");
  return res.json();
}

export async function getResults(jobId: string): Promise<ResultsResponse> {
  const res = await fetch(`${BASE}/results/${jobId}`, { headers: authHeaders() });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to fetch results");
  }
  return res.json();
}

// ─── Evidence API ─────────────────────────────────────────────────────
export async function uploadEvidence(file: File): Promise<any> {
  const formData = new FormData();
  formData.append("file", file);
  const token = getAccessToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const res = await fetch(`${BASE}/evidence/upload`, {
    method: "POST", headers, body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Upload failed");
  }
  return res.json();
}

// ─── Legacy Analysis API ──────────────────────────────────────────────
export async function startAnalysis(url: string): Promise<{ job_id: string }> {
  const res = await fetch(`${BASE}/analyze`, {
    method: "POST", headers: authHeaders(),
    body: JSON.stringify({ url }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to start analysis");
  }
  return res.json();
}

export async function getStatus(jobId: string): Promise<StatusResponse> {
  const res = await fetch(`${BASE}/status/${jobId}`, { headers: authHeaders() });
  if (!res.ok) throw new Error("Failed to fetch status");
  return res.json();
}

// ─── Claims Workflow API ──────────────────────────────────────────────
export async function extractClaims(content: string, source: string = "text", sessionId?: string): Promise<{
  session_id: string;
  claims: any[];
  total: number;
  source: string;
}> {
  const body: any = { content, source };
  if (sessionId) body.session_id = sessionId;

  const res = await fetch(`${BASE}/claims/extract`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Failed to extract claims");
  }
  return res.json();
}

export async function verifyClaims(claimIds: string[], sessionId: string, useRagContext: boolean = true): Promise<{
  session_id: string;
  results: any[];
  total_verified: number;
}> {
  const res = await fetch(`${BASE}/claims/verify`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ claim_ids: claimIds, session_id: sessionId, use_rag_context: useRagContext }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || "Verification failed");
  }
  return res.json();
}

export async function getSessionClaims(sessionId: string): Promise<{
  session_id: string;
  claims: any[];
  selected_ids: string[];
  source: string | null;
  claim_count: number;
}> {
  const res = await fetch(`${BASE}/claims/session/${sessionId}`, { headers: authHeaders() });
  if (!res.ok) throw new Error("Failed to load session claims");
  return res.json();
}

export async function selectClaims(sessionId: string, claimIds: string[]): Promise<any> {
  const res = await fetch(`${BASE}/claims/session/${sessionId}/select`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify(claimIds),
  });
  if (!res.ok) throw new Error("Failed to select claims");
  return res.json();
}

// ─── Helpers ──────────────────────────────────────────────────────────
export function formatTimestamp(seconds: number | null): string {
  if (seconds === null || seconds === undefined) return "—";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  return `${m}:${String(s).padStart(2, "0")}`;
}

export function verdictColor(verdict: string | null): string {
  switch (verdict) {
    case "True": return "#4ade80";
    case "Mostly True": return "#86efac";
    case "Partially True": return "#fbbf24";
    case "Misleading": return "#fb923c";
    case "False": return "#f87171";
    default: return "#94a3b8";
  }
}

export function verdictClass(verdict: string | null): string {
  switch (verdict) {
    case "True": return "true-verdict text-green-400 border-green-500/20 bg-green-500/5";
    case "Mostly True": return "mostly-true-verdict text-green-300 border-green-500/10 bg-green-500/5";
    case "Partially True": return "partially-true-verdict text-amber-400 border-amber-500/20 bg-amber-500/5";
    case "Misleading": return "misleading-verdict text-orange-400 border-orange-500/20 bg-orange-500/5";
    case "False": return "false-verdict text-red-400 border-red-500/20 bg-red-500/5";
    default: return "unverifiable-verdict text-slate-400 border-slate-500/20 bg-slate-500/5";
  }
}

export function verdictIcon(verdict: string | null): string {
  switch (verdict) {
    case "True": return "✓";
    case "Mostly True": return "✓";
    case "Partially True": return "◑";
    case "Misleading": return "⚠";
    case "False": return "✗";
    default: return "?";
  }
}

export function categoryIcon(category: string | null): string {
  const icons: Record<string, string> = {
    statistical: "📊", historical: "📜", scientific: "🔬", geographic: "🌍",
    attribution: "💬", legal: "⚖️", economic: "💰", general_fact: "📋",
    political: "🏛️", technology: "💻", medicine: "🏥", finance: "💵",
    sports: "⚽", education: "🎓", environment: "🌿", entertainment: "🎬",
    business: "🏢", health: "❤️", social_issues: "👥", military: "🎖️",
    religion: "🕊️", culture: "🎭", ai: "🤖", software_engineering: "👨‍💻",
    mathematics: "🔢", psychology: "🧠", climate: "🌱", cybersecurity: "🔒",
    startups: "🚀", real_estate: "🏠", law: "⚖️", other: "📌",
  };
  return icons[category || ""] || "📌";
}

export function categoryLabel(category: string | null): string {
  if (!category) return "General";
  return category.split("_").map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
}

export function priorityLabel(priority: number | null): string {
  switch (priority) {
    case 5: return "Critical";
    case 4: return "High";
    case 3: return "Medium";
    case 2: return "Low";
    case 1: return "Lowest";
    default: return "Medium";
  }
}

export function sourceTypeLabel(type: string | null): string {
  if (!type) return "Web Resource";
  switch (type.toLowerCase()) {
    case "wikipedia": return "Wikipedia";
    case "pubmed": return "PubMed Central";
    case "semantic_scholar": return "Academic Paper";
    case "web": return "General Web";
    case "news": return "News Source";
    case "fact_checker": return "Fact Checker";
    case "government": return "Government Database";
    default: return type.charAt(0).toUpperCase() + type.slice(1);
  }
}

export function reliabilityLabel(score: number | null): string {
  if (score === null || score === undefined) return "Unknown Reliability";
  if (score >= 5) return "Highly Trustworthy";
  if (score >= 4) return "Reliable Source";
  if (score >= 3) return "Generally Credible";
  if (score >= 2) return "Exercise Caution";
  return "Unreliable Source";
}

export function authorityBadgeColor(level: string | null): string {
  if (!level) return "text-ghost border-wire bg-wire/10";
  switch (level.toLowerCase()) {
    case "institutional":
    case "high":
      return "text-signal border-signal/20 bg-signal/5";
    case "peer_reviewed":
    case "medium":
      return "text-accent border-accent/20 bg-accent/5";
    case "standard":
    case "low":
      return "text-caution border-caution/20 bg-caution/5";
    default:
      return "text-ghost border-wire bg-wire/10";
  }
}



