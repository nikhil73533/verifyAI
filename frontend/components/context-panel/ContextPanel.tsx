import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FileText, Compass, BookOpen } from "lucide-react";

interface ContextPanelProps {
  selectedClaimText: string | null;
  ragContext: Array<{
    text: string;
    filename: string;
    score: number;
  }>;
  loading: boolean;
}

export function ContextPanel({
  selectedClaimText,
  ragContext,
  loading,
}: ContextPanelProps) {
  return (
    <div className="flex flex-col h-full bg-card border-l border-border select-none animate-slide-in-right">
      {/* Header */}
      <div className="p-4 border-b border-border">
        <h2 className="text-lg font-bold tracking-tight flex items-center gap-2">
          <BookOpen className="h-5 w-5 text-primary" /> Retrieved Context
        </h2>
        <p className="text-xs text-muted-foreground">
          Semantic retrieval results from uploaded documents & knowledge base.
        </p>
      </div>

      {/* Selected Claim Box */}
      {selectedClaimText && (
        <div className="p-4 bg-muted/40 border-b border-border">
          <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground block mb-1">
            Selected Claim
          </span>
          <p className="text-xs font-semibold leading-relaxed text-foreground italic">
            &ldquo;{selectedClaimText}&rdquo;
          </p>
        </div>
      )}

      {/* RAG Context Output */}
      <ScrollArea className="flex-1 p-4">
        {loading ? (
          <div className="flex flex-col gap-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-28 w-full rounded-lg bg-muted/20 border border-border/40 animate-pulse flex items-center justify-center text-xs text-muted-foreground"
              >
                Retrieving semantic matches...
              </div>
            ))}
          </div>
        ) : ragContext.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full py-16 text-center select-none">
            <Compass className="h-12 w-12 text-muted-foreground/30 mb-3" />
            <h3 className="text-sm font-bold tracking-tight text-foreground">No Semantic Context</h3>
            <p className="text-xs text-muted-foreground max-w-[200px] mt-1 mx-auto">
              {selectedClaimText
                ? "No matching facts or chunks found in semantic memory for this claim."
                : "Select a verified claim in the center panel to view its retrieved RAG context."}
            </p>
          </div>
        ) : (
          <div className="flex flex-col gap-4 pb-8">
            <h4 className="text-xs font-bold uppercase tracking-wider text-foreground mb-1">
              Top Semantic Chunks ({ragContext.length})
            </h4>

            {ragContext.map((chunk, i) => (
              <Card
                key={i}
                className="bg-muted/10 border-border/40 hover:bg-muted/20 transition-colors shadow-sm"
              >
                <CardHeader className="p-3 pb-1 flex flex-row items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-foreground flex items-center gap-1.5 truncate max-w-[180px]">
                    <FileText className="h-3.5 w-3.5 text-muted-foreground" />
                    {chunk.filename}
                  </span>
                  <Badge variant="secondary" className="text-[10px] py-0 px-1.5 font-medium">
                    Score: {chunk.score.toFixed(3)}
                  </Badge>
                </CardHeader>
                <CardContent className="p-3 pt-1">
                  <p className="text-xs text-muted-foreground leading-relaxed whitespace-pre-wrap">
                    {chunk.text}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}
