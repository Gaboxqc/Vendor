# 018: Accounts and sessions

17 December 2026

Passwords are hashed with Argon2id (`argon2-cffi`, its default settings) and need at least 8 characters. Usernames are kept as typed and shown that way, but they are unique and matched without regard to capitals, so `Ana` and `ana` are one account and either logs in (changed 17 December 2026 at Gabriel's request; at first they were stored in lowercase). When a username does not exist, login still checks a password against a throwaway hash, so a wrong user and a wrong password take as long and get the same answer, `wrong_login`. A disabled account gets that answer too.

Logging in gives the browser a random 32-byte token in the `vendor_session` cookie (`HttpOnly`, `Secure`, `SameSite=Lax`, 30 days). The `session` table keeps only its SHA-256, so a copy of the database logs nobody in. A plain hash is enough here because the token is random, unlike a password. Every request looks the session up together with its account, so a disabled account stops working on its next request. Logging in also deletes expired sessions.

Private endpoints are protected where their routers are added in `app/main.py`, not one by one, so a new endpoint is private unless it is put with the open ones on purpose. A test reads every path from the API's own schema and proves each one answers 401 without a session. Open: `POST /api/login`, `POST /api/search/run` (its own secret) and `GET /api/health`.

Any POST, PUT, PATCH or DELETE whose `Origin` header names another site gets 403. A request with no `Origin` passes: browsers always send one with a change from a page, and the scheduler sends none.

The first admin comes from `python run.py admin <username>`, which asks for the password twice without showing it. The lockout columns, `failed_logins` and `locked_until`, are created now and used from task 16 (decision 019).
