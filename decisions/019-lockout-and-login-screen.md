# 019: Lockout and the login screen

17 December 2026

Ten wrong passwords for one account within 15 minutes lock it for 15 minutes (requirement 6). The count starts at the first wrong password and is kept in `failed_logins` and `first_failed_at`. A wrong password 15 minutes or more after the first starts a new count. A right password, or the end of a lock, clears it. This is a fixed window, not a sliding one, so one more column covers it instead of a table of failures.

While an account is locked, even the right password is refused, and tries during the lock do not make it longer. Someone can still lock a seller out on purpose; design.md accepts that for version 1.

A locked account gets exactly the answer a wrong user or a wrong password gets, `wrong_login`, after the same Argon2 check. Telling a seller "locked" would tell a stranger which usernames exist. Instead the login screen always says that 10 failed tries lock the account for 15 minutes. The account row is locked during login (`SELECT ... FOR UPDATE`), so guesses sent at once are all counted.

The screen asks `GET /api/me` when it opens. No session shows the login screen; any 401 later sends the seller back to it and forgets what the last account saw. There is no router: one screen at a time is enough until Cuenta and Administrar arrive in tasks 17 and 18.
