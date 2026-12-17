# 021: Cuenta, money and password

17 December 2026

Every account has money available, starting at $100 as requirements.md says. Until now the column was empty for everyone, so migration 0006 sets the empty ones to $100 and makes the column required with $100 as its default. `GET /finds` leaves out anything whose Amazon price plus shipping is more than the seller's money. With the starting $100, the first example in requirements.md ($99 plus $8.40 of shipping) is left out on purpose.

`PATCH /me` changes the money, the password, or both, always for the session's account; anything else in the body is ignored. Money is text, whole dollars or cents from $0 to $99,999.99 (`money_looks_wrong` otherwise). A new password needs the current one (`wrong_password`, 403, so the screen does not take it for a lost session) and at least 8 characters. Changing it ends every other session of the account and keeps the one that changed it. Everything is checked before anything is saved, so a refused request changes nothing. Wrong current passwords do not count toward the login lockout: the person already has a session, and Argon2 makes each guess slow.

The header has two buttons, Comprar and Cuenta, that switch screens without a router, chosen by Gabriel for now. Every screen keeps the address `/vendor`, so a refresh opens Comprar. React Router (listed in design.md) can come once there are more screens; the server would then need to answer every screen's address with the app.

After the money changes, the screen drops the saved Comprar list, so Comprar loads it again and never shows a product the money no longer covers.
