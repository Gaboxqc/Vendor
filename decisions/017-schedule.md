# 017: One cron-job.org job, calling twice at each search time

17 December 2026

cron-job.org runs one job in the `America/Managua` time zone, at minutes 0 and 3 of 7:00, 13:00 and 19:00. Each call is `POST /api/search/run` with the `X-Search-Secret` header. The times spread the searches over the day the sellers are awake, 6 hours apart, so each pair is well past the 2-hour gap that makes a search due (decision 015), and Siman and Walmart are read once a day, on the 7:00 run (decision 014).

cron-job.org closes a call after 30 seconds, and a sleeping Render server takes about a minute to answer. So the call at :00 usually fails, but it wakes the server. The call at :03 starts the search and answers 202. Both calls are in one job on purpose: cron-job.org switches off a job after a run of failed calls in a row, and here every failure is followed by a success. Two jobs were rejected, because the wake-up job would fail every time and be switched off within days, and the secret would be stored twice. Calling `/api/health` to wake the server was rejected for the same reason.

Each finished search writes one line to Render's log, such as `Search finished: Siman ok, 212; Walmart ok, 98; DealNews ok, 84`. Uvicorn sets up only its own loggers, so `app/main.py` sends the app's messages from info up to standard error.
