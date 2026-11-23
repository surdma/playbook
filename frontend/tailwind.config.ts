import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
        mono: [
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Consolas",
          "monospace",
        ],
      },
      colors: {
        canvas: "#0c0c0e",
        inset: "#101013",
        surface: "#131316",
        elevated: "#1a1a1f",
        input: "#0e0e11",
        hover: "#212128",
        line: "#232329",
        lineDefault: "#2b2b33",
        lineStrong: "#3a3a45",
        accent: {
          DEFAULT: "#ea580c",
          hover: "#f97316",
          pressed: "#c2410c",
        },
      },
    },
  },
  plugins: [],
};

export default config;
