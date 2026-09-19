/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        ink: {
          DEFAULT: "#10201C",
          950: "#0b1714",
          900: "#10201C",
          850: "#142723",
          800: "#19312c",
          700: "#22413a",
          600: "#2e554d",
        },
        turf: {
          deep: "#1B4332",
          dark: "#122a20",
          mid: "#245741",
          light: "#2d6a4f",
        },
        chalk: {
          DEFAULT: "#FAFAF7",
          muted: "rgba(250, 250, 247, 0.65)",
          faint: "rgba(250, 250, 247, 0.28)",
          line: "rgba(250, 250, 247, 0.12)",
        },
        // Reserved strictly for the model's confidence number
        confidence: {
          gold: "#E9C46A",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
      },
      fontWeight: {
        normal: "400",
        bold: "600",
      },
    },
  },
  plugins: [],
}
