# Vendor frontend

React with TypeScript, built with Vite, styled with Tailwind, data loaded with TanStack Query. Needs Node.js 20.19+ or 22.12+.

## Set up once

Install Node.js once, if it is missing: `winget install OpenJS.NodeJS.LTS`, then open a new terminal.

From this `frontend` folder:

```
npm install
```

## Commands

| Does | Command | Run from |
|---|---|---|
| Starts the screens at http://localhost:5173 | `npm run dev` | `frontend` |
| Everything CI runs | `python run.py check` | the top folder |
| Tests (backend and frontend) | `python run.py test` | the top folder |
| Tests, frontend only | `npm test` | `frontend` |
| Linting | `npm run lint` | `frontend` |
| Types (strict) | `npm run types` | `frontend` |
| Production build into `dist` | `npm run build` | `frontend` |

While developing, `npm run dev` sends every `/api/...` call to the FastAPI server at http://localhost:8000, so start the backend too (see `backend/README.md`).

The colors and the Archivo typeface are set once in `src/index.css`, from "Screens" in `design.md`. Only those colors exist in Tailwind, and `earned` (yellow) is for money earned and nothing else.
