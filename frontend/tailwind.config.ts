import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        pti: {
          dark: "#0A1628",
          medium: "#1B3A6B",
          gold: "#E8A020",
          white: "#FFFFFF",
          green: "#2D7D46",
          red: "#C0392B",
          "google-blue": "#378ADD",
          "meta-purple": "#7F77DD",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      backgroundImage: {
        "pti-gradient": "linear-gradient(135deg, #0A1628 0%, #1B3A6B 100%)",
      },
    },
  },
  plugins: [],
};

export default config;
