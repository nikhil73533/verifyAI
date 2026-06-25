import React from "react";

interface ThreePanelLayoutProps {
  leftPanel: React.ReactNode;
  centerPanel: React.ReactNode;
  rightPanel: React.ReactNode;
  showRightPanel?: boolean;
}

export function ThreePanelLayout({
  leftPanel,
  centerPanel,
  rightPanel,
  showRightPanel = true,
}: ThreePanelLayoutProps) {
  return (
    <div className="flex h-full w-full overflow-hidden bg-background">
      {/* Left Panel: Claims Panel */}
      <div className="w-[380px] shrink-0 h-full border-r border-border">
        {leftPanel}
      </div>

      {/* Center Panel: Verification Reports / Message Board */}
      <div className="flex-1 h-full flex flex-col min-w-0 bg-background">
        {centerPanel}
      </div>

      {/* Right Panel: RAG Semantic Context Panel */}
      {showRightPanel && (
        <div className="w-[360px] shrink-0 h-full border-l border-border bg-card">
          {rightPanel}
        </div>
      )}
    </div>
  );
}
