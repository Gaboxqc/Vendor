# 006: Database sessions, filters in code

16 December 2026

Sessions live in the database so that disabling an account works at once. Private data is filtered in the code by the session's account, with a test for each endpoint. If strangers ever get accounts, move to row-level security.
