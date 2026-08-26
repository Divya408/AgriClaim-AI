import React from "react";

const ITEMS = [
  { id: "dashboard", label: "Dashboard", hint: "Overview" },
  { id: "assessment", label: "New Assessment", hint: "Image · text · voice" },
  { id: "knowledge", label: "Knowledge Base", hint: "Documents" },
  { id: "sources", label: "Sources", hint: "Retrieved evidence" },
  { id: "reports", label: "Reports", hint: "Past assessments" },
];

export default function Sidebar({ active, onSelect, demoMode }) {
  return (
    <aside className="w-64 shrink-0 border-r border-soil/15 bg-paperDark/60 flex flex-col">
      <div className="px-6 py-6 ledger-rule">
        <div className="font-display text-2xl tracking-tight text-ink">AgriClaim<span className="text-brick">.</span>AI</div>
        <p className="font-mono text-[11px] text-soil/70 mt-1 leading-snug">
          Crop loss &amp; insurance<br/>claim assistance
        </p>
      </div>

      <nav className="flex-1 py-4">
        {ITEMS.map((item) => {
          const isActive = active === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelect(item.id)}
              className={`focus-ring w-full text-left px-6 py-3 border-l-4 transition-colors ${
                isActive
                  ? "border-brick bg-paper text-ink"
                  : "border-transparent text-soil/80 hover:bg-paper/60 hover:text-ink"
              }`}
            >
              <div className="font-display text-base">{item.label}</div>
              <div className="font-mono text-[10px] uppercase tracking-wide text-soil/50">{item.hint}</div>
            </button>
          );
        })}
      </nav>

      <div className="px-6 py-4 ledger-rule border-t">
        <div className={`inline-flex items-center gap-2 font-mono text-[11px] px-2 py-1 rounded ${demoMode ? "bg-wheatLight/30 text-soil" : "bg-sage/20 text-sageDark"}`}>
          <span className={`w-1.5 h-1.5 rounded-full ${demoMode ? "bg-wheat" : "bg-sage"}`} />
          {demoMode ? "Demo mode" : "Live LLM"}
        </div>
      </div>
    </aside>
  );
}
