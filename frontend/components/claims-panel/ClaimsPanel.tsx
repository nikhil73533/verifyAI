import { useState, useMemo } from "react";
import { Search, SlidersHorizontal, CheckSquare, Square, RefreshCw } from "lucide-react";
import { ExtractedClaim } from "@/types/claims";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { formatTimestamp, categoryIcon } from "@/services/api";
import { cn } from "@/lib/utils";


interface ClaimsPanelProps {
  claims: ExtractedClaim[];
  selectedClaimIds: string[];
  onSelectionChange: (ids: string[]) => void;
  onVerify: () => void;
  verifying: boolean;
}

export function ClaimsPanel({
  claims,
  selectedClaimIds,
  onSelectionChange,
  onVerify,
  verifying,
}: ClaimsPanelProps) {
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedType, setSelectedType] = useState<string | null>(null);

  // Extract unique categories and types for filtering
  const categories = useMemo(() => {
    const set = new Set(claims.map((c) => c.category));
    return Array.from(set).filter(Boolean);
  }, [claims]);

  const types = useMemo(() => {
    const set = new Set(claims.map((c) => c.claim_type));
    return Array.from(set).filter(Boolean);
  }, [claims]);

  // Filtered claims
  const filteredClaims = useMemo(() => {
    return claims.filter((c) => {
      const matchesSearch = c.claim.toLowerCase().includes(search.toLowerCase());
      const matchesCategory = !selectedCategory || c.category === selectedCategory;
      const matchesType = !selectedType || c.claim_type === selectedType;
      return matchesSearch && matchesCategory && matchesType;
    });
  }, [claims, search, selectedCategory, selectedType]);

  const allFilteredSelected = useMemo(() => {
    if (filteredClaims.length === 0) return false;
    return filteredClaims.every((c) => selectedClaimIds.includes(c.id));
  }, [filteredClaims, selectedClaimIds]);

  const handleSelectAll = () => {
    if (allFilteredSelected) {
      // Deselect all filtered
      const filteredIds = filteredClaims.map((c) => c.id);
      onSelectionChange(selectedClaimIds.filter((id) => !filteredIds.includes(id)));
    } else {
      // Select all filtered
      const filteredIds = filteredClaims.map((c) => c.id);
      const newSelection = Array.from(new Set([...selectedClaimIds, ...filteredIds]));
      onSelectionChange(newSelection);
    }
  };

  const handleToggleClaim = (id: string) => {
    if (selectedClaimIds.includes(id)) {
      onSelectionChange(selectedClaimIds.filter((x) => x !== id));
    } else {
      onSelectionChange([...selectedClaimIds, id]);
    }
  };

  return (
    <div className="flex flex-col h-full bg-card border-r border-border select-none animate-slide-in-left">
      {/* Header */}
      <div className="p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold tracking-tight flex items-center gap-2">
            📋 Extracted Claims
            <Badge variant="secondary" className="ml-1">
              {claims.length}
            </Badge>
          </h2>
          {selectedClaimIds.length > 0 && (
            <span className="text-xs text-muted-foreground font-medium">
              {selectedClaimIds.length} selected
            </span>
          )}
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-4.5 w-4.5 text-muted-foreground" />
          <Input
            placeholder="Search claims..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 h-9"
          />
        </div>

        {/* Filters Summary */}
        <div className="flex flex-wrap gap-1.5 items-center">
          {selectedCategory && (
            <Badge
              variant="secondary"
              className="cursor-pointer hover:bg-destructive hover:text-destructive-foreground transition-colors"
              onClick={() => setSelectedCategory(null)}
            >
              Category: {selectedCategory} ✕
            </Badge>
          )}
          {selectedType && (
            <Badge
              variant="secondary"
              className="cursor-pointer hover:bg-destructive hover:text-destructive-foreground transition-colors"
              onClick={() => setSelectedType(null)}
            >
              Type: {selectedType} ✕
            </Badge>
          )}
          {(selectedCategory || selectedType) && (
            <Button
              variant="link"
              onClick={() => {
                setSelectedCategory(null);
                setSelectedType(null);
              }}
              className="text-xs h-auto p-0"
            >
              Clear filters
            </Button>
          )}
        </div>
      </div>

      <Separator />

      {/* Bulk Actions */}
      <div className="px-4 py-2 bg-muted/30 flex items-center justify-between text-xs">
        <button
          onClick={handleSelectAll}
          className="flex items-center gap-1.5 text-muted-foreground hover:text-foreground font-medium transition-colors"
          disabled={filteredClaims.length === 0}
        >
          {allFilteredSelected ? (
            <>
              <Square className="h-3.5 w-3.5" /> Deselect All
            </>
          ) : (
            <>
              <CheckSquare className="h-3.5 w-3.5" /> Select All Filtered ({filteredClaims.length})
            </>
          )}
        </button>
      </div>

      <Separator />

      {/* Claims List */}
      <ScrollArea className="flex-1">
        {filteredClaims.length === 0 ? (
          <div className="p-8 text-center text-sm text-muted-foreground">
            {claims.length === 0
              ? "No claims extracted yet. Upload a document or analyze a YouTube video!"
              : "No claims match the search or filter criteria."}
          </div>
        ) : (
          <div className="divide-y divide-border">
            {filteredClaims.map((claim) => {
              const isSelected = selectedClaimIds.includes(claim.id);
              return (
                <div
                  key={claim.id}
                  onClick={() => handleToggleClaim(claim.id)}
                  className={cn(
                    "p-3.5 flex items-start gap-3 cursor-pointer transition-colors duration-150 hover:bg-muted/40",
                    isSelected && "bg-primary/5 hover:bg-primary/10 border-l-2 border-primary"
                  )}
                >
                  <Checkbox
                    checked={isSelected}
                    onCheckedChange={() => handleToggleClaim(claim.id)}
                    className="mt-1"
                  />
                  <div className="flex-1 flex flex-col gap-1.5">
                    <p className="text-sm font-medium leading-normal text-foreground">
                      {claim.claim}
                    </p>

                    <div className="flex flex-wrap gap-1.5 items-center text-xs text-muted-foreground">
                      <span className="flex items-center gap-1">
                        {categoryIcon(claim.category)} {claim.category}
                      </span>
                      <span>•</span>
                      <span className="capitalize">{claim.claim_type}</span>
                      {claim.timestamp !== null && (
                        <>
                          <span>•</span>
                          <span>⏱ {formatTimestamp(claim.timestamp)}</span>
                        </>
                      )}
                      <span>•</span>
                      <Badge
                        variant="outline"
                        className={cn(
                          "py-0 px-1 text-[10px] uppercase font-bold",
                          claim.priority >= 4
                            ? "border-destructive/40 text-destructive bg-destructive/5"
                            : "border-muted text-muted-foreground"
                        )}
                      >
                        P{claim.priority}
                      </Badge>
                      {claim.status === "verified" && (
                        <Badge className="ml-auto bg-green-500/20 text-green-400 py-0 px-1 text-[10px] border-green-500/30">
                          Verified
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </ScrollArea>

      {/* Verify Button Area */}
      <div className="p-4 bg-muted/20 border-t border-border flex flex-col gap-2">
        <Button
          onClick={onVerify}
          disabled={selectedClaimIds.length === 0 || verifying}
          className="w-full font-semibold shadow-md relative"
        >
          {verifying ? (
            <>
              <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
              Verifying {selectedClaimIds.length} Claims...
            </>
          ) : (
            `Verify Selected Claims (${selectedClaimIds.length})`
          )}
        </Button>
        <p className="text-[10px] text-center text-muted-foreground">
          Verification will run on demand only for the claims you have selected above.
        </p>
      </div>
    </div>
  );
}
