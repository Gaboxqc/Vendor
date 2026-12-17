# 016: How the TypeScript types are generated

17 December 2026

`python run.py types` asks FastAPI for its schema (no database needed) and turns it into `frontend/src/api/schema.d.ts` with `openapi-typescript`. The file is committed, and `python run.py check` regenerates it and fails if it differs, ignoring line endings, so a changed field breaks CI and not the app.

`openapi-typescript` 7.13 needs TypeScript 5's compiler API, which TypeScript 7 no longer has, and npm puts a peer dependency at the top, next to the screens' TypeScript 7. So the generator lives in `frontend/tools/types` with its own `package.json` and lock file, pinned to `openapi-typescript` 7.13.0 and TypeScript 5.9.3. `run.py` installs it there with `npm ci` when it is missing, and `npm audit` checks it too. Downgrading the screens to TypeScript 5, `--legacy-peer-deps`, and writing the types by hand were rejected. Move the generator back into `frontend` once it supports TypeScript 7.
