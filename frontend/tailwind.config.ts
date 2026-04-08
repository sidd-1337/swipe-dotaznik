import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: "#FBBF24",
          hover: "#F59E0B",
          light: "#FEF3C7",
        },
        accent: {
          DEFAULT: "#10B981",
          hover: "#059669",
        },
        danger: {
          DEFAULT: "#EF4444",
          hover: "#DC2626",
        },
        surface: "#FFFFFF",
        background: "#F9FAFB",
        "text-primary": "#111827",
        "text-secondary": "#6B7280",
      },
    },
  },
  plugins: [require("@tailwindcss/forms")],
};

export default config;
