# 030: Backup

18 December 2026

**What.** `python run.py backup` saves the live Neon database, the one `LIVE_DATABASE_URL` in `.env` names, with PostgreSQL's own `pg_dump` in its compressed format. A separate key keeps a backup from ever reading the PC's development database by mistake, and the address stays out of the repo. `pg_dump` is found on the PATH, or else in the PostgreSQL 17 folder in Program Files.

**Safe with secrets.** The password goes to `pg_dump` as `PGPASSWORD`, never in its arguments, so it does not show among running programs; a test proves it. `--no-owner --no-privileges` lets the file load into any empty database, on the PC or a new Neon one. The file lands in `backups/`, which git ignores, named by the time in Managua. A failed run deletes its half-written file.

**Checked.** On the PC, a backup of the development database was restored into a new empty database: every table had the same number of rows, the migration version matched, and the app logged in, listed Comprar, Precios and Mis compras and recorded a purchase against it. That database was then dropped. CI cannot repeat the round trip, since its `pg_dump` is another version, so its tests build the `pg_dump` run without starting it. The restore steps are in `backend/README.md`.
