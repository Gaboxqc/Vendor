# Working on Vendor

Vendor finds tech deals on Amazon worth reselling in Nicaragua. Read `requirements.md`, `design.md` and `tasks.md` before changing anything.

## Stack

React with TypeScript, built with Vite, for the screens on Vercel. Every screen is a React component (`decisions/008-react.md`). A small FastAPI search engine on Render. The data, logins, matching and the buying rule live in the `/vendor` section of the Gabox API, repo `gabox-api` (`decisions/032-screens-on-vercel-data-in-gabox-api.md`): change them there. The screens call the API's own address, and the portfolio dashboard login opens Vendor as admin (`decisions/033-dashboard-login-is-vendor-admin.md`).

## Commands

Gabriel's PC is Windows and CI is Linux, so every command goes through one Python script, `run.py`, that works on both.

| Command | Does | Added in task |
|---|---|---|
| `python run.py dev` | Runs the screens and the search engine, against the Gabox API on the PC | 5, 32 |
| `python run.py check` | Everything CI runs: tests, linting, types, dependencies, secrets | 4 |
| `python run.py test` | Tests only, backend and frontend | 2, 3 |
| `python run.py types` | Regenerates the TypeScript types from the API | 13 |
| `python run.py backup` | Saves a copy of Vendor's tables | 26 |

## How to work

- Work in the clone on Gabriel's PC, `C:\Users\Gabox\PycharmProjects\Vendor`. Code, tests and the database run there. See `decisions/010-local-development.md`.
- Run `python run.py check` on the PC before every push.
- Take the next open task in `tasks.md`. One task, one branch, one pull request.
- Write the test with the code. A task is done when its "done when" check passes, CI is green and its box is ticked.
- Stop after each group and wait for Gabriel's approval.
- If something important is unclear, ask. If a document is wrong, say so and fix the document first.
- Record important decisions in `decisions/`, a few lines each.

## Conventions

- Code, comments and documents in English. Everything the seller sees in Spanish, using vos as in Nicaragua: "comprá", "tenés", "revisá".
- Money is `Decimal` in Python, `NUMERIC` in the database and text in JSON. Dates are UTC, shown in Managua time.
- In gabox-api, `api/vendor/rule.py` and `api/vendor/matching.py` never touch the network or the database. The buying rule exists only in `rule.py`.
- An unclear match is no match.
- Every private endpoint has a test proving that another account gets 404.
- Every database change is a migration in gabox-api that can go back.
- Tests read saved pages. They never call the real sites.
- Colors, type and layout come from "Screens" in `design.md`. Yellow is the main color: main actions, the open screen, focus and money earned. Profit always has a word next to it, never color alone.

## Never

- Put a password, secret, database address, real account or real sale in the repo. It is public. Local passwords and addresses go in `.env`, which git ignores.
- Read Amazon or Facebook with a program, or post to them.
- Ignore `robots.txt`, skip the 2-second pause, or work around a site that blocks us.
- Delete saved prices because a site failed or returned nothing.
- Take the account from the request. It always comes from the session.
- Add a feature, dependency or abstraction that the documents do not have. Ask first.
- Push to `main` after task 4, or skip, delete or weaken a test to get CI green.
