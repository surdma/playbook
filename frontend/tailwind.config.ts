import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: {
          canvas: "#0C0C0E",
          inset: "#101013",
          surface: "#131316",
          elevated: "#1A1A1F",
          input: "#0E0E11",
          "border-subtle": "#232329",
          "border-default": "#2B2B33",
          "border-strong": "#3A3A45",
        },
        vermilion: {
          DEFAULT: "#EA580C",
          hover: "#F97316",
          pressed: "#C2410C",
        },
        signal: {
          prime: "#22C55E",
          warn: "#EAB308",
          danger: "#EF4444",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      borderRadius: {
        card: "10px",
        control: "6px",
        tag: "4px",
        pill: "999px",
      },
    },
  },
  plugins: [],
};

export default config;
