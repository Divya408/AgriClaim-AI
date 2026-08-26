import React from "react";

// A field-instrument-style dial (evokes a rain gauge / soil moisture meter)
// used as the signature visual element for the AI severity estimate.
export default function SeverityGauge({ percent = 0, confidence = 0 }) {
  const clamped = Math.max(0, Math.min(100, percent));
  const angle = -120 + (clamped / 100) * 240; // -120deg .. +120deg sweep
  const needleColor = clamped >= 60 ? "#9C3D2E" : clamped >= 30 ? "#B8860B" : "#5C7A5E";

  const ticks = Array.from({ length: 13 }, (_, i) => -120 + i * 20);

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 220 160" className="w-56 h-40" role="img" aria-label={`Estimated visible damage severity ${clamped} percent`}>
        <defs>
          <radialGradient id="dialFace" cx="50%" cy="40%" r="75%">
            <stop offset="0%" stopColor="#F7F4E8" />
            <stop offset="100%" stopColor="#E3DEC9" />
          </radialGradient>
        </defs>

        <path d="M 20 130 A 90 90 0 1 1 200 130" fill="url(#dialFace)" stroke="#4A3826" strokeWidth="2" />

        {ticks.map((t, i) => {
          const rad = (t * Math.PI) / 180;
          const x1 = 110 + 82 * Math.sin(rad);
          const y1 = 130 - 82 * Math.cos(rad);
          const x2 = 110 + 92 * Math.sin(rad);
          const y2 = 130 - 92 * Math.cos(rad);
          return (
            <line
              key={i}
              x1={x1} y1={y1} x2={x2} y2={y2}
              stroke="#4A3826"
              strokeWidth={i % 3 === 0 ? 2 : 1}
              opacity={i % 3 === 0 ? 0.8 : 0.4}
            />
          );
        })}

        {/* colour bands: low / moderate / high severity */}
        <path d="M 34 130 A 76 76 0 0 1 76 62" fill="none" stroke="#5C7A5E" strokeWidth="6" opacity="0.55" strokeLinecap="round" />
        <path d="M 76 62 A 76 76 0 0 1 144 62" fill="none" stroke="#D9A93B" strokeWidth="6" opacity="0.55" strokeLinecap="round" />
        <path d="M 144 62 A 76 76 0 0 1 186 130" fill="none" stroke="#C1543F" strokeWidth="6" opacity="0.55" strokeLinecap="round" />

        <g style={{ transform: `rotate(${angle}deg)`, transformOrigin: "110px 130px", transition: "transform 700ms ease-out" }}>
          <line x1="110" y1="130" x2="110" y2="50" stroke={needleColor} strokeWidth="3" strokeLinecap="round" />
        </g>
        <circle cx="110" cy="130" r="7" fill={needleColor} stroke="#242B1F" strokeWidth="1" />

        <text x="110" y="150" textAnchor="middle" fontFamily="IBM Plex Mono, monospace" fontSize="10" fill="#4A3826">
          0 — 100% visible severity
        </text>
      </svg>
      <div className="text-center -mt-2">
        <div className="font-display text-4xl text-ink">{clamped.toFixed(0)}%</div>
        <div className="font-mono text-xs text-soil/70 mt-1">confidence {confidence.toFixed(2)}</div>
      </div>
    </div>
  );
}
