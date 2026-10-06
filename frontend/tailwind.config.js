/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // One neutral scale; club kit colours are the only data colour.
        canvas: "#FAFAF9",
        paper:  "#FFFFFF",
        wash:   "#F3F3F1",
        line: {
          DEFAULT: "#E7E7E4",
          strong:  "#D3D3CF",
        },
        ink: {
          DEFAULT: "#0C0D0E",
          2: "#3F4245",
          3: "#666A6E",
          4: "#A2A5A8",
        },
        // The single accent: a lime ring on primary actions and live state.
        lime: {
          DEFAULT: "#A3C43A",
          ink:     "#4A600E",
        },
        pos:  "#1F7A4D",
        neg:  "#B42318",
        warn: "#9A5B00",
      },
      fontFamily: {
        sans: ["Satoshi", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      letterSpacing: {
        display: "-0.035em",
        heading: "-0.02em",
      },
      transitionTimingFunction: {
        out: "cubic-bezier(0.16, 1, 0.3, 1)",
      },
    },
  },
  plugins: [],
}
