/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter Variable"', "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      colors: {
        // brand: a deep field green, with a turmeric accent
        brand: {
          50: "#f0f7f1", 100: "#dcede0", 200: "#bbdbc3", 300: "#8ec19d", 400: "#5ea173",
          500: "#3d8456", 600: "#2c6a43", 700: "#245537", 800: "#1f442e", 900: "#1a3827", 950: "#0d1f15",
        },
        spice: { 50: "#fffbeb", 100: "#fef3c7", 300: "#fcd34d", 400: "#fbbf24", 500: "#f59e0b", 600: "#d97706" },
        ink: {
          50: "#f7f7f5", 100: "#efeeea", 200: "#e2e0da", 300: "#cbc8bf", 400: "#a19d92",
          500: "#78746a", 600: "#5c5950", 700: "#46443d", 800: "#2e2d29", 900: "#1c1b18",
        },
      },
      boxShadow: {
        card: "0 1px 2px rgb(28 27 24 / 0.04), 0 1px 3px rgb(28 27 24 / 0.06)",
        lift: "0 4px 12px -2px rgb(28 27 24 / 0.08), 0 2px 4px -2px rgb(28 27 24 / 0.05)",
        pop: "0 20px 40px -12px rgb(28 27 24 / 0.25)",
      },
      keyframes: {
        "fade-in": { from: { opacity: 0 }, to: { opacity: 1 } },
        "slide-in": { from: { transform: "translateX(100%)" }, to: { transform: "translateX(0)" } },
        "pop-in": { from: { opacity: 0, transform: "translateY(8px) scale(.98)" }, to: { opacity: 1, transform: "none" } },
      },
      animation: {
        "fade-in": "fade-in .15s ease-out",
        "slide-in": "slide-in .22s cubic-bezier(.2,.8,.2,1)",
        "pop-in": "pop-in .18s cubic-bezier(.2,.8,.2,1)",
      },
    },
  },
  plugins: [],
};
