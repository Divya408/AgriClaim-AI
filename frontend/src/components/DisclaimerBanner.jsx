import React from "react";

export default function DisclaimerBanner() {
  return (
    <div className="paper-card border-l-4 !border-l-brick px-5 py-3 rounded-sm shadow-paper">
      <p className="font-mono text-[11px] leading-relaxed text-soil">
        <span className="text-brick font-medium">DISCLAIMER — </span>
        AgriClaim AI provides AI-assisted crop assessment and information retrieval. It does not
        provide official insurance approval, legal advice, or an official crop-loss assessment.
        Final decisions rest with the concerned insurer or government authority.
      </p>
    </div>
  );
}
