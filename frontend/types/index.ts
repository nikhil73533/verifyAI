export type VideoStatus = "PENDING" | "PROCESSING" | "COMPLETED" | "FAILED";

export interface VideoInfo {
  id: string;
  youtube_url: string;
  title: string | null;
  channel: string | null;
  duration: number | null;
  trust_score: number | null;
  status: VideoStatus;
  total_claims_extracted: number | null;
  claims_after_triage: number | null;
  methodology_summary: string | null;
  created_at: string;
}

export interface Source {
  id: string;
  claim_id: string;
  title: string | null;
  url: string | null;
  snippet: string | null;
  source_type: string | null;
  reliability_score: number | null;
  authority_level: "primary" | "expert" | "secondary" | null;
  is_relevant: boolean | null;
  created_at: string;
}

export type Verdict = "True" | "False" | "Partially True" | "Misleading" | "Unverifiable";

export type ClaimCategory = string;

export interface Claim {
  id: string;
  video_id: string;
  timestamp: number | null;
  claim_text: string;
  category: ClaimCategory | null;
  priority: number | null;
  has_absolutist_language: boolean;
  check_approach: string | null;
  verdict: Verdict | null;
  confidence: number | null;
  explanation: string | null;
  methodology: string | null;
  source_quality_summary: string | null;
  language_flags: string[] | null;
  suggested_correction: string | null;
  review_verdict: Verdict | null;
  review_confidence: number | null;
  review_notes: string | null;
  created_at: string;
  sources: Source[];
}

export interface ScoreStats {
  trust_score: number;
  total_claims: number;
  true_claims: number;
  false_claims: number;
  partially_true_claims: number;
  misleading_claims: number;
  unverifiable_claims: number;
  avg_source_reliability: number;
  avg_source_count: number;
  claims_with_primary_sources: number;
  claims_with_absolutist_language: number;
  high_priority_claims: number;
  category_breakdown: Record<string, number>;
}

export interface ResultsResponse {
  video_info: VideoInfo;
  trust_score: number | null;
  claims: Claim[];
  stats: ScoreStats;
  methodology_summary: string | null;
}

export interface StatusResponse {
  job_id: string;
  status: VideoStatus;
  error_message?: string;
}

// ─── Chat Types ───────────────────────────────────────────────────────
export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  metadata_json?: any;
  video_id?: string | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string | null;
  message_count: number;
  last_message_preview: string | null;
}

export interface ConversationDetail extends Conversation {
  messages: ChatMessage[];
}

export interface ChatResponse {
  conversation_id: string;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
  analysis_job_id: string | null;
  request_type: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserProfile {
  id: string;
  email: string;
  display_name: string | null;
  is_active: boolean;
  created_at: string;
}
