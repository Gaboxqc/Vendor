# 010: Development happens on Gabriel's PC

17 December 2026

All code is written, run and tested in the clone on Gabriel's Windows PC. The development database is PostgreSQL 17 installed directly on the PC, not in Docker: it is lighter, needs no WSL, and starts with Windows. Its passwords live in a `.env` file at the top of the repo that git ignores.

GitHub CI still checks every pull request, against its own empty PostgreSQL. Render and Neon are unchanged: they run the live app (decisions 003 and 005). Only development moved.
