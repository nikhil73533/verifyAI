export interface ExtractedClaim {
  id: string;
  claim: string;
  timestamp: number | null;
  source: string;
  category: string;
  confidence: number;
  claim_type: 'verifiable' | 'assertion' | 'statement' | 'opinion';
  priority: number;
  has_absolutist_language: boolean;
  check_approach: string;
  status: 'extracted' | 'selected' | 'verifying' | 'verified' | 'failed';
}

export interface VerificationResult {
  claim_id: string;
  claim_text: string;
  verdict: 'True' | 'Mostly True' | 'Partially True' | 'Misleading' | 'False' | 'Unverifiable';
  confidence: number;
  explanation: string;
  reasoning: string;
  methodology: string;
  sources: Array<{
    title: string | null;
    url: string | null;
    snippet: string | null;
    source_type: string | null;
    reliability_score: number | null;
    authority_level: string | null;
  }>;
  rag_context?: Array<{
    text: string;
    filename: string;
    score: number;
  }> | null;
  suggested_correction: string | null;
}
