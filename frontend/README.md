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
| Regenerates `src/api/schema.d.ts` after an API change | `python run.py types` | the top folder |

While developing, `npm run dev` sends every `/api/...` call to the FastAPI server at http://localhost:8000, so start the backend too (see `backend/README.md`).

The colors, corners and the Archivo typeface are set once in `src/index.css`, from "Screens" in `design.md`. Only those colors exist in Tailwind. `earned` (yellow) is the main color. Shared button, field and page styles are in `src/ui.ts`. Icons come from `lucide-react`; the logo is `Logo` in `src/components/Wordmark.tsx`.

The home page screenshots in `src/assets/landing/` are of the real screens with made-up products, not real accounts or sales.

## On Vercel

The screens are their own Vercel project, built from this folder (decision 032). Sellers open them at `gabrielmayorga.dev/vendor`: the personal site forwards `/vendor/api/...` to the Gabox API and every other `/vendor` path to this project, without the `/vendor` part. `vercel.json` sets the build and the security headers, and keeps long cache times for the hashed files in `assets/`.

Opened on the project's own address, `/vendor/` still works: `vercel.json` sends `/vendor/api/...` to the Gabox API and strips `/vendor` from everything else. Logging in only works through `gabrielmayorga.dev`, because the API accepts changes only from there.

Project settings on Vercel: Root Directory `frontend`, framework Vite. Nothing else needs setting; the screens have no secrets.

## Types from the API

`src/api/schema.d.ts` is generated from FastAPI's schema and committed (decision 007). After changing an endpoint, run `python run.py types` and commit the new file. `python run.py check` fails while the file and the API disagree.

The generator, `openapi-typescript`, lives in `tools/types` with its own `package.json`, because it needs TypeScript 5 and the screens use TypeScript 7 (decision 016). `run.py` installs it there the first time.
