# 015: The first API, and estimated weights

17 December 2026

**Weights.** Amazon shows weights, but we never read Amazon with a program. So a product nobody has weighed gets a fixed estimate for its kind, from `app/weights.py`: earbuds 0.5 lb, watch 0.75, controller 1, headphones 1.5, speaker 2, tablet 2, laptop 6, soundbar 8, console 10. They lean high, because a weight guessed too low undercounts shipping and costs money, while one too high only hides a find. TVs vary too much to guess, and phones pay a flat fee. A product with no weight and no estimate stays out of `/finds` until a seller types its weight from the Amazon page (task 21). The estimate is worked out on each request, not saved, so changing the table changes every product not yet weighed. No weight read by a program, no weight-guessing library, and estimates in the settings table were rejected for now: that table arrives in task 18.

**Search trigger.** `POST /api/search/run` needs the `X-Search-Secret` header to equal `SEARCH_SECRET`, compared in constant time. A server with no secret refuses every call. A search is due when the last one started 2 hours ago or more, so the scheduler's second call, 3 minutes after the wake-up call, starts nothing. It answers 202 at once and searches in the background.

**Finds.** Each product's cheapest active deal against its matched, in-stock, not rejected shop prices from the last 30 days; only Buy is listed, most profit first. Dates are worked out in Managua time as a fixed UTC-6, which needs no time zone package on Windows. Until task 15 `/finds` and `/sources` need no session; they show only shared data. The money filter waits for task 17.
