const fs = require('fs');
const file = 'app/page.tsx';
let content = fs.readFileSync(file, 'utf8');

// Imports
content = content.replace(
  'import { Button, Input, Badge, Card } from "@/components/CustomUI";',
  `import { Button, Input, Badge, Card } from "@/components/CustomUI";\nimport { Check, X, Plus, Search, MessageSquare, Trash2, LogOut, Paperclip, Send, AlertCircle, PlayCircle, FileText, CheckCircle2, AlertTriangle, HelpCircle, User, Loader2, Link as LinkIcon, Menu } from "lucide-react";`
);

// Colors and borders
content = content.replace(/bg-\[#0b0d14\]/g, 'bg-background');
content = content.replace(/bg-\[#10131c\]/g, 'bg-surface/50');
content = content.replace(/bg-\[#141825\]/g, 'bg-surface');
content = content.replace(/bg-\[#1a1f30\]/g, 'bg-surface hover:bg-surface/80');
content = content.replace(/bg-\[#0c0e15\]/g, 'bg-background');
content = content.replace(/bg-\[#0d0f17\]/g, 'bg-surface/30');
content = content.replace(/bg-\[#0e111a\]/g, 'bg-surface');
content = content.replace(/bg-slate-900\/60/g, 'bg-surface/60');
content = content.replace(/bg-slate-900\/40/g, 'bg-surface/40');
content = content.replace(/bg-slate-900\/80/g, 'bg-surface/80');
content = content.replace(/bg-slate-900/g, 'bg-surface');
content = content.replace(/bg-slate-950\/60/g, 'bg-surface/40');
content = content.replace(/bg-slate-950/g, 'bg-background');
content = content.replace(/bg-slate-800/g, 'bg-surface border-border');

content = content.replace(/border-slate-800/g, 'border-border');
content = content.replace(/border-slate-850\/80/g, 'border-border');
content = content.replace(/border-slate-850\/60/g, 'border-border');
content = content.replace(/border-slate-850/g, 'border-border');
content = content.replace(/border-slate-900/g, 'border-border');
content = content.replace(/border-slate-700/g, 'border-border');

content = content.replace(/text-slate-100/g, 'text-foreground');
content = content.replace(/text-slate-200/g, 'text-foreground');
content = content.replace(/text-slate-300/g, 'text-text-secondary');
content = content.replace(/text-slate-350/g, 'text-text-secondary');
content = content.replace(/text-slate-400/g, 'text-muted-foreground');
content = content.replace(/text-slate-500/g, 'text-muted-foreground');

// Violets to primary
content = content.replace(/violet-600/g, 'primary');
content = content.replace(/violet-500/g, 'primary');
content = content.replace(/violet-650/g, 'primary/90');
content = content.replace(/violet-550/g, 'primary');
content = content.replace(/violet-400/g, 'primary');
content = content.replace(/violet-300/g, 'primary-foreground/80');
content = content.replace(/violet-900\/30/g, 'primary/20');
content = content.replace(/violet-900\/50/g, 'primary/30');

// Emeralds to success
content = content.replace(/emerald-500/g, 'success');
content = content.replace(/emerald-400/g, 'success');

// Buttons and Icons
content = content.replace(/✓/g, '<Check className="w-5 h-5" />');
content = content.replace(/✕/g, '<X className="w-4 h-4" />');
content = content.replace(/<span>\+<\/span> New Chat Session/g, '<Plus className="w-4 h-4" /> <span>New Chat Session</span>');
content = content.replace(/⇥/g, '<LogOut className="w-4 h-4" />');
content = content.replace(/📋/g, '<FileText className="w-4 h-4" />');
content = content.replace(/🔍/g, '<Search className="w-8 h-8 text-primary" />');
content = content.replace(/🎬/g, '<PlayCircle className="w-4 h-4 text-primary" />');
content = content.replace(/🔬/g, '<Search className="w-4 h-4 text-primary" />');
content = content.replace(/📎 Upload Document/g, '<Paperclip className="w-4 h-4 mr-1.5" /> Upload');
content = content.replace(/➔/g, '<Send className="w-4 h-4 ml-0.5" />');
content = content.replace(/📎/g, '<Paperclip className="w-4 h-4" />');

// Custom layout mappings
content = content.replace(/app-layout flex h-screen w-screen overflow-hidden bg-background font-sans text-foreground/g, 'flex h-screen w-screen overflow-hidden bg-background text-foreground');
content = content.replace(/sidebar w-\[270px\] shrink-0 border-r border-border bg-surface\/50 flex flex-col/g, 'w-[280px] shrink-0 border-r border-border bg-surface/30 flex flex-col z-20 backdrop-blur-xl transition-all hidden md:flex');
content = content.replace(/new-chat-btn mx-4 mt-4 py-2 px-3/g, 'mx-4 mt-4 py-2.5 px-3 bg-primary hover:bg-primary/90 text-primary-foreground font-semibold rounded-lg text-sm shadow-sm flex items-center gap-2 transition-all');
content = content.replace(/conversation-list flex-1 overflow-y-auto px-2 py-3 flex flex-col gap-1/g, 'flex-1 overflow-y-auto px-3 py-3 flex flex-col gap-1.5 scrollbar-thin');
content = content.replace(/conversation-item w-full text-left px-3 py-2\.5 rounded-lg transition-all text-xs flex items-center justify-between group cursor-pointer/g, 'w-full text-left px-3 py-2.5 rounded-lg transition-all text-sm flex items-center justify-between group cursor-pointer');

// More custom mappings
content = content.replace(/main-content/g, 'relative flex-1 flex flex-col min-w-0');
content = content.replace(/welcome-state/g, 'flex-1 flex flex-col items-center justify-center p-8 animate-fade-in');
content = content.replace(/welcome-icon/g, 'flex items-center justify-center rounded-2xl');
content = content.replace(/welcome-title/g, 'text-3xl font-extrabold text-foreground tracking-tight');
content = content.replace(/suggestion-grid grid grid-cols-1 md:grid-cols-2 gap-3 w-full mb-8 max-w-xl mx-auto/g, 'grid grid-cols-1 md:grid-cols-2 gap-4 w-full mb-8 max-w-2xl mx-auto');
content = content.replace(/suggestion-card/g, 'group p-4 bg-surface/50 hover:bg-surface border border-border rounded-2xl text-left transition-all hover:border-primary/50 shadow-sm hover:shadow-md');
content = content.replace(/centered-input-wrapper/g, 'w-full max-w-2xl mx-auto bg-surface/50 backdrop-blur-md border border-border rounded-2xl p-4 shadow-xl ring-1 ring-border');

// Chat interface updates
content = content.replace(/chat-messages/g, 'flex-1 overflow-y-auto p-4 md:p-6 scroll-smooth');
content = content.replace(/chat-messages-inner max-w-3xl mx-auto flex flex-col gap-6 py-6 pb-24 text-left/g, 'max-w-4xl mx-auto flex flex-col gap-6 py-6 pb-32 text-left');
content = content.replace(/chat-input-area/g, 'p-4 md:p-6 bg-gradient-to-t from-background via-background to-transparent absolute bottom-0 left-0 right-0 z-10');
content = content.replace(/chat-input-wrapper max-w-3xl/g, 'max-w-4xl');
content = content.replace(/chat-input-box/g, 'flex items-end bg-surface border border-border rounded-2xl p-2 shadow-sm focus-within:border-primary focus-within:ring-1 focus-within:ring-primary transition-all');

// Fix loader
content = content.replace(/border-t-transparent/g, 'border-t-transparent animate-spin');
content = content.replace(/animate-\[shimmer_1\.5s_infinite\] bg-\[length:200%_100%\]/g, 'animate-shimmer bg-[length:200%_100%]');

// Fix duplicate User/VerifyAI label alignment
content = content.replace(/message-avatar w-8 h-8/g, 'w-8 h-8 rounded-xl flex items-center justify-center font-bold text-sm flex-shrink-0 shadow-sm ring-1 ring-border/50');
content = content.replace(/message flex gap-4 p-5 rounded-2xl border/g, 'flex gap-4 p-5 md:p-6 rounded-2xl border animate-fade-in');

fs.writeFileSync(file, content);
console.log('UI fixes applied successfully!');
