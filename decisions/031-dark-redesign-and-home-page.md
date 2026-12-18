# 031: Second dark redesign and home page

18 December 2026

**What.** Gabriel asked for a minimalist, modern dark look with yellow as the main color, rounded corners, more use of wide screens, and a home page that explains the project with animations and screenshots.

**Yellow.** It was only for money earned. Now it also marks the main action of each form, the open screen and keyboard focus. Profit keeps its meaning because it always carries the word "Ganas" or "Ganancia".

**Type.** `@fontsource/archivo` became `@fontsource-variable/archivo`: the same font, with its width axis, so headings can use Archivo at its widest. Self-hosted as before.

**Logo, voseo and icons.** Gabriel's logo, one stroke, is drawn in the yellow in the header, the home page and the browser tab. Every text the seller sees uses vos, as people speak in Nicaragua ("Comprá", "Ganás", "Revisá tu conexión"). Icons come from `lucide-react`, next to the words on the tabs, buttons and home page, and are hidden from screen readers.

**Home page.** Someone who is not logged in sees it at /vendor; Entrar opens the login screen and "Volver al inicio" goes back. No router was added. The screenshots are of the real screens with made-up products. Motion plays once, on load or when a section scrolls into view, and is off for anyone who asks for less motion.
