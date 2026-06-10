import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#15171a",
        graphite: "#2f3438",
        mist: "#f4f6f6",
        line: "#d7dddf",
        teal: "#177e75",
        amber: "#b7791f",
        danger: "#b42318"
      },
      boxShadow: {
        panel: "0 1px 2px rgba(21, 23, 26, 0.06)"
      }
    }
  },
  plugins: []
};

export default config;

