# 014: The search job

17 December 2026

`app/search.py` runs one search under a PostgreSQL advisory lock (`pg_try_advisory_lock`). A second search that finds the lock taken stops at once and reads nothing. The lock is released when the run ends, and if releasing fails the connection is closed, which releases it too.

Siman and Walmart are read when their last good read is 20 hours old or more, so about once a day; a shop that failed is read again on the next run. DealNews is read on every run. Each site is saved in its own transaction, with a `source_run` row written before reading. A site that raises anything, or returns zero products, is recorded as failed and none of its saved rows change. After a good shop read, items no longer listed are marked out of stock, never deleted.

A deal is saved by its link under the `product` with its matching key. A deal whose title gives no key is not saved, since it can never match and nobody could price it. `is_phone` comes from the key (decision 011 already reads it from the title), because phones pay a flat shipping fee. Weight is left empty: no document says yet where an estimated weight comes from, and task 12 needs an answer.

Matching runs after every search, over all saved shop items, with `same_product`. Matches that no longer hold are dropped, but a rejected match is never touched, so it does not come back.
