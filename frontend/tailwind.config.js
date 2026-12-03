/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        imizi: {
          50: "#eefbf4",
          100: "#d6f5e3",
          500: "#15803d",
          600: "#166534",
          700: "#14532d",
          accent: "#0284c7",
          gold: "#ca8a04",
        },
      },
    },
  },
  plugins: [],
};
