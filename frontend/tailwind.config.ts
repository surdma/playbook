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
        /* Exact AuraVibe Warm Obsidian + Signal Vermilion palette */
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
          foreground: "#ffffff",
        },
        /* shadcn/ui semantic tokens mapped to Warm Obsidian + Signal Vermilion */
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        border: "hsl(var(--border))",
        ring: "hsl(var(--ring))",
      },
      data: {
        checked: "checked",
        unchecked: "unchecked",
        active: "active",
        open: "open",
        closed: "closed",
        disabled: "disabled",
        placeholder: "placeholder",
        horizontal: 'orientation="horizontal"',
        vertical: 'orientation="vertical"',
        "starting-style": "starting-style",
        "ending-style": "ending-style",
      },
    },
  },
  plugins: [],
};

export default config;
