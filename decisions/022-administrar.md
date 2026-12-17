# 022: Administrar, accounts and shared settings

17 December 2026

**Who.** Every Administrar route depends on `current_admin`, which runs before the body is read, so a seller gets 403 (`admin_only`) whatever they send. `GET /settings` is open to every seller, as design.md says; changing them is admin only.

**Accounts.** `GET /accounts` lists every account by name, with no money. `POST /accounts` creates a seller with a first password the admin gives them; they start with $100 and change the password in Cuenta. A name taken in any capitals is `username_taken` (409). `PATCH /accounts/{id}` takes a new password, `disabled`, or both. A new password or a disable deletes every session of that account in the same transaction, so the next request from it gets 401. A new password also lifts a lockout, for the seller who forgot theirs. Enabling brings no session back. The admin cannot change their own account here (`not_yourself`): their password is in Cuenta, and disabling it would leave nobody to enable it. There is no way to make another admin; only Gabriel is one (requirements.md).

**Settings.** The `settings` table holds one row (a check keeps its id at 1) with the numbers that `rule.Settings` had built in, which migration 0007 copies. `rule.py` stays pure: `GET /finds` reads the row and passes it in, so a change reaches every seller's Comprar on its next load. The API sends shares as percentages ("25.00") and stores them as fractions (0.2500). Each number has limits (for example the exchange rate above 0, the share under the cheapest price below 99%), checked all together before saving. A comma is refused, not dropped, since in Spanish it can be the decimal point.

**Screen.** An Administrar button in the header, shown only to the admin. Cuentas lists accounts with "Nueva contraseña" and "Desactivar"/"Activar", and a form for a new one. Ajustes sends only the numbers that changed.
