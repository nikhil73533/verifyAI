import { VerificationResult } from "@/types/claims";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { formatTimestamp, categoryIcon, verdictColor, verdictIcon } from "@/services/api";
import { ShieldCheck, HelpCircle, AlertTriangle, ExternalLink } from "lucide-react";

interface VerificationResultsProps {
  results: VerificationResult[];
  verifying: boolean;
  onSelectClaim: (claimText: string) => void;
}

export function VerificationResults({
  results,
  verifying,
  onSelectClaim,
}: VerificationResultsProps) {
  if (results.length === 0 && !verifying) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-center bg-background select-none animate-fade-in">
        <ShieldCheck className="h-16 w-16 text-muted-foreground/30 mb-4" />
        <h3 className="text-lg font-bold tracking-tight text-foreground">No Verification Results</h3>
        <p className="text-sm text-muted-foreground max-w-md mt-1">
          Select claims from the left panel and click &quot;Verify Selected Claims&quot; to begin the multi-source verification process.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-background animate-fade-in">
      {/* Header */}
      <div className="p-4 border-b border-border flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold tracking-tight flex items-center gap-2">
            🛡️ Verification Reports
            <Badge variant="secondary" className="ml-1">
              {results.length}
            </Badge>
          </h2>
          <p className="text-xs text-muted-foreground">
            Multi-source cross-referencing and fact-checking results.
          </p>
        </div>
      </div>

      {/* Main content scroll area */}
      <ScrollArea className="flex-1 p-4">
        <div className="flex flex-col gap-6 max-w-4xl mx-auto pb-12">
          {verifying && (
            <div className="flex items-center gap-3 p-4 rounded-lg border border-primary/20 bg-primary/5 animate-pulse">
              <div className="h-4 w-4 rounded-full border-2 border-primary border-t-transparent animate-spin" />
              <span className="text-sm font-medium text-foreground">
                Retrieving evidence and checking sources for your selected claims...
              </span>
            </div>
          )}

          {results.map((res) => {
            const color = verdictColor(res.verdict);
            return (
              <Card
                key={res.claim_id}
                onClick={() => onSelectClaim(res.claim_text)}
                className="overflow-hidden border-border bg-card/40 hover:bg-card/70 transition-all duration-200 cursor-pointer shadow-md hover:shadow-lg hover:border-border/80 group"
              >
                {/* Colored Top Bar */}
                <div
                  className="h-1.5 w-full transition-all duration-200"
                  style={{ backgroundColor: color }}
                />

                <CardHeader className="p-5 pb-3">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <Badge
                        style={{
                          backgroundColor: `${color}22`,
                          color: color,
                          borderColor: `${color}44`,
                        }}
                        variant="outline"
                        className="py-1 px-2.5 font-bold uppercase tracking-wide text-xs flex items-center gap-1.5"
                      >
                        <span className="text-sm leading-none">{verdictIcon(res.verdict)}</span>
                        {res.verdict}
                      </Badge>
                      <Badge variant="secondary" className="text-xs font-semibold py-1 px-2">
                        Confidence: {Math.round(res.confidence)}%
                      </Badge>
                    </div>
                  </div>

                  <CardTitle className="text-base font-semibold leading-relaxed text-foreground mt-3 group-hover:text-primary transition-colors">
                    &ldquo;{res.claim_text}&rdquo;
                  </CardTitle>
                </CardHeader>

                <CardContent className="p-5 pt-0 flex flex-col gap-4">
                  {/* Verdict Details & Reasoning */}
                  <div className="text-sm text-muted-foreground leading-relaxed bg-muted/20 p-4 rounded-lg border border-border/40">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-foreground mb-1">
                      Reasoning & Explanation
                    </h4>
                    <p>{res.explanation}</p>
                  </div>

                  {res.suggested_correction && (
                    <div className="text-sm leading-relaxed bg-amber-500/5 p-4 rounded-lg border border-amber-500/20 text-amber-300">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-amber-400 mb-1 flex items-center gap-1">
                        <AlertTriangle className="h-3.5 w-3.5" /> Suggested Correction / Context
                      </h4>
                      <p className="italic font-medium">&ldquo;{res.suggested_correction}&rdquo;</p>
                    </div>
                  )}

                  {/* Sources List */}
                  {res.sources && res.sources.length > 0 && (
                    <div className="flex flex-col gap-2">
                      <h4 className="text-xs font-bold uppercase tracking-wider text-foreground">
                        Supporting Evidence Sources
                      </h4>
                      <div className="flex flex-col gap-2">
                        {res.sources.map((src, i) => (
                          <div
                            key={i}
                            className="flex flex-col gap-1 p-3 rounded-md bg-muted/40 hover:bg-muted/65 transition-colors border border-border/30"
                          >
                            <div className="flex items-center justify-between text-xs">
                              <span className="font-semibold text-foreground flex items-center gap-1.5">
                                <Badge variant="outline" className="py-0 px-1.5 text-[9px] uppercase">
                                  {src.source_type || "web"}
                                </Badge>
                                {src.title || "Untitled Source"}
                              </span>
                              {src.reliability_score !== null && (
                                <span className="text-muted-foreground">
                                  Reliability: {src.reliability_score}/5
                                </span>
                              )}
                            </div>
                            {src.snippet && (
                              <p className="text-xs text-muted-foreground leading-normal mt-1 italic">
                                &ldquo;{src.snippet}&rdquo;
                              </p>
                            )}
                            {src.url && (
                              <a
                                href={src.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-[11px] text-primary hover:underline flex items-center gap-1 mt-1 font-medium w-fit"
                              >
                                <ExternalLink className="h-3 w-3" /> View Source URL
                              </a>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      </ScrollArea>
    </div>
  );
}
