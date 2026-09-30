/** @type {import('tailwindcss').Config} */
module.exports = {
    blocklist: ["overline"],
    darkMode: ["class"],
    content: ["./src/**/*.{js,jsx,ts,tsx}", "./public/index.html"],
    theme: {
        extend: {
            fontFamily: {
                display: ["Inter", "ui-sans-serif", "sans-serif"],
                sans: ["Inter", "ui-sans-serif", "sans-serif"],
                mono: ["Inter", "ui-sans-serif", "sans-serif"],
            },
            borderRadius: {
                lg: "var(--radius)",
                md: "calc(var(--radius) - 2px)",
                sm: "calc(var(--radius) - 4px)",
            },
            colors: {
                background: "hsl(var(--background))",
                foreground: "hsl(var(--foreground))",
                /* Alexander light system: warm parchment canvas, ink type, restrained gold.
                   `obsidian` stays the deep ink used for text on gold surfaces. */
                obsidian: "#1a1509",
                ink: "#1a1509",
                surface: "#ffffff",
                canvas: "#faf7f1",
                parchment: "#f4efe5",
                gold: {
                    DEFAULT: "#c8a24a",
                    light: "#8f6b16",
                    deep: "#6f5210",
                    pale: "#e7d6a8",
                    muted: "#a9852c",
                },
                /* Semantic social accents — used sparingly next to gold. */
                date: {
                    DEFAULT: "rgb(var(--date) / <alpha-value>)",
                    deep: "rgb(var(--date-deep) / <alpha-value>)",
                    pale: "rgb(var(--date-pale) / <alpha-value>)",
                },
                connect: {
                    DEFAULT: "rgb(var(--connect) / <alpha-value>)",
                    deep: "rgb(var(--connect-deep) / <alpha-value>)",
                    pale: "rgb(var(--connect-pale) / <alpha-value>)",
                },
                discover: {
                    DEFAULT: "rgb(var(--discover) / <alpha-value>)",
                    deep: "rgb(var(--discover-deep) / <alpha-value>)",
                    pale: "rgb(var(--discover-pale) / <alpha-value>)",
                },
                /* The whole application already styles with `slate-*` and `white/xx`.
                   Remapping them here converts every existing screen to the light
                   system in one place instead of touching hundreds of classes:
                   slate-100 is now the darkest ink, slate-600 the softest, and
                   `white` becomes a warm ink so `bg-white/[0.03]` reads as a tint
                   and `border-white/10` as a hairline rule. */
                white: "#1a1509",
                slate: {
                    50: "#0f0c05",
                    100: "#1a1509",
                    200: "#2a2314",
                    300: "#3d3420",
                    400: "#6b5f45",
                    500: "#8a7d61",
                    600: "#a89b80",
                    700: "#c9bfa8",
                    800: "#e4dcc9",
                    900: "#f4efe5",
                    950: "#faf7f1",
                },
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
                accent: {
                    DEFAULT: "hsl(var(--accent))",
                    foreground: "hsl(var(--accent-foreground))",
                },
                destructive: {
                    DEFAULT: "hsl(var(--destructive))",
                    foreground: "hsl(var(--destructive-foreground))",
                },
                border: "hsl(var(--border))",
                input: "hsl(var(--input))",
                ring: "hsl(var(--ring))",
            },
            keyframes: {
                "accordion-down": {
                    from: { height: "0" },
                    to: { height: "var(--radix-accordion-content-height)" },
                },
                "accordion-up": {
                    from: { height: "var(--radix-accordion-content-height)" },
                    to: { height: "0" },
                },
                sheen: {
                    "0%": { backgroundPosition: "0% 50%" },
                    "100%": { backgroundPosition: "200% 50%" },
                },
                rise: {
                    from: { opacity: "0", transform: "translateY(14px)" },
                    to: { opacity: "1", transform: "translateY(0)" },
                },
            },
            animation: {
                "accordion-down": "accordion-down 0.2s ease-out",
                "accordion-up": "accordion-up 0.2s ease-out",
                sheen: "sheen 6s linear infinite",
                rise: "rise 0.5s cubic-bezier(0.16, 1, 0.3, 1) both",
            },
        },
    },
    plugins: [require("tailwindcss-animate")],
};
