import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        helix: {
          ink: "#07121f",
          surface: "#0f2135",
          panel: "#11263d",
          border: "#244562",
          teal: "#34d7c3",
          gold: "#f6b94f",
          rose: "#ff7272"
        }
      },
      boxShadow: {
        panel: "0 16px 50px rgba(2, 8, 20, 0.35)"
      }
    }
  },
  plugins: []
};

export default config;

