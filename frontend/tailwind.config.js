/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#EEEADA",
        paperDark: "#E3DEC9",
        ink: "#242B1F",
        soil: "#4A3826",
        sage: "#5C7A5E",
        sageDark: "#3F5A42",
        wheat: "#B8860B",
        wheatLight: "#D9A93B",
        brick: "#9C3D2E",
        brickLight: "#C1543F",
      },
      fontFamily: {
        display: ["Fraunces", "serif"],
        body: ["Inter", "sans-serif"],
        mono: ["IBM Plex Mono", "monospace"],
      },
      boxShadow: {
        paper: "0 1px 2px rgba(36,43,31,0.08), 0 6px 18px rgba(36,43,31,0.08)",
      },
    },
  },
  plugins: [],
}

