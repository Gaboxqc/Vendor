# Verification

How each box in `requirements.md` and each risk in `design.md` was checked (task 27). A test is named as `file::test` for pytest and `file > "test"` for Vitest; `python run.py check` runs them all, and `backend/tests/test_verification.py` fails if a box or risk has no row here, or if a test named here no longer exists. A check by hand says what was done and when. A row marked **Waiting for Gabriel** needs a step only he can take, and its box stays open until then.

## Requirements

### 1. See what to buy

| Requirement | How it was checked |
|---|---|
| A $99 product of 1.2 lb with a cheapest local price of C$6,500 shows Buy, a maximum of $119.82 and a profit of $52.88. | `gabox-api/tests/vendor/test_vendor_rule.py::test_first_example_is_a_buy_with_its_maximum_and_profit`, and through the API `gabox-api/tests/vendor/test_vendor_api.py::test_finds_gives_the_first_example` |
| The same product at $130 shows Skip. | `gabox-api/tests/vendor/test_vendor_rule.py::test_same_product_at_130_is_a_skip` |
| A $200 phone with a cheapest local price of C$12,000 shows Buy and a maximum of $203.75. | `gabox-api/tests/vendor/test_vendor_rule.py::test_phone_example_is_a_buy_with_its_maximum` |
| The list is ordered by profit, highest first. | `gabox-api/tests/vendor/test_vendor_api.py::test_finds_is_ordered_by_profit_and_uses_the_cheapest_deal`, and the screen keeps that order: `frontend/src/pages/ComprarPage.test.tsx > "shows each product in the API's order, with cost and profit"` |
| Each product shows the Amazon price, shipping, every local price with its date and link, and a link to the deal. | `frontend/src/pages/ComprarPage.test.tsx > "opens the prices and costs under the product"` |
| Each seller sets how much money they have. It starts at $100. Anything that costs more than that, shipping included, is not in the list. | `gabox-api/tests/vendor/test_vendor_accounts.py::test_a_new_account_starts_with_100_dollars`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_a_seller_changes_their_money`, `gabox-api/tests/vendor/test_vendor_api.py::test_lowering_the_money_to_50_removes_everything_that_costs_more`, `gabox-api/tests/vendor/test_vendor_api.py::test_the_money_counts_shipping` |
| An estimated weight says so. If the seller corrects it, the answer updates. | `frontend/src/pages/ComprarPage.test.tsx > "opens the prices and costs under the product"` shows "Peso estimado"; `gabox-api/tests/vendor/test_vendor_products.py::test_a_corrected_weight_replaces_the_estimate_and_changes_the_answer_for_everyone` |
| A deal disappears when its end date passes, or 7 days after it was posted. | `gabox-api/tests/vendor/test_vendor_api.py::test_finds_leaves_out_what_is_not_a_buy`, with a deal ended a minute ago and one posted 7 days and a minute ago |

### 2. Trust the match

| Requirement | How it was checked |
|---|---|
| Deal and shop product match only if brand, model, version, storage and size agree. AirPods Pro 3 never match AirPods 3, a case, or "tipo AirPods". | `gabox-api/tests/vendor/test_vendor_matching.py::test_real_pair_gives_the_right_answer` over 40 or more real title pairs, `gabox-api/tests/vendor/test_vendor_matching.py::test_airpods_pro_3_never_match_airpods_3`, `gabox-api/tests/vendor/test_vendor_matching.py::test_copies_accessories_used_and_offers_have_no_key` |
| The seller can mark a match as wrong. It stops counting for everyone and does not come back. | `gabox-api/tests/vendor/test_vendor_products.py::test_a_rejected_match_stops_counting_for_everyone`, `gabox-api/tests/vendor/test_vendor_products.py::test_a_rejected_match_is_still_rejected_after_the_next_search` |

### 3. Check the prices that matter

| Requirement | How it was checked |
|---|---|
| The list has at most 20 deals with no local price that counts, best chance first. | `gabox-api/tests/vendor/test_vendor_prices.py::test_price_checks_come_best_chance_first_and_stop_at_20` |
| Each one shows the lowest local price that would make it a Buy, and a link that opens a Marketplace search for it. | `gabox-api/tests/vendor/test_vendor_prices.py::test_a_price_check_shows_the_price_needed_and_a_marketplace_search`, `gabox-api/tests/vendor/test_vendor_rule.py::test_the_price_needed_is_a_buy_and_a_cent_less_is_not`, `frontend/src/pages/PreciosPage.test.tsx > "shows each product with the price needed and its links"` |
| When the seller types a price, the answer appears without reloading the page. | `frontend/src/pages/PreciosPage.test.tsx > "shows the answer without reloading the page"`. Also by hand on the PC on 18 December 2026: a price typed at 360 px showed the profit in place of the form |
| Every account sees that price, its date, and where it was seen. Nobody sees who typed it. | `gabox-api/tests/vendor/test_vendor_prices.py::test_a_price_typed_by_one_account_changes_the_answer_for_another` |

### 4. Record what I bought and sold

| Requirement | How it was checked |
|---|---|
| A purchase saves product, quantity, price paid and date. | `gabox-api/tests/vendor/test_vendor_purchases.py::test_a_purchase_keeps_shipping_and_the_expected_profit`, `frontend/src/components/PurchaseForm.test.tsx > "records a purchase with the Amazon price and today to start"` |
| A sale saves price and date, and shows the real profit next to the expected one. | `gabox-api/tests/vendor/test_vendor_purchases.py::test_a_sale_shows_the_real_profit_next_to_the_expected_one`, `frontend/src/pages/MisComprasPage.test.tsx > "shows a purchase and its sale with real profit next to the expected one"` |
| After a seller's first sale of a product, their own last sale price replaces the local price for them. | `gabox-api/tests/vendor/test_vendor_own_sales.py::test_a_sellers_last_sale_changes_the_maximum_for_them_and_nobody_else` |
| No account can read or change another account's purchases, sales or money, even by calling the API directly. | `gabox-api/tests/vendor/test_vendor_purchases.py::test_each_endpoint_answers_404_for_another_sellers_data`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_the_account_changed_is_always_the_sessions` |

### 5. Write the listing

| Requirement | How it was checked |
|---|---|
| The text is in Spanish and has the product name, its condition and the price in córdobas. | `gabox-api/tests/vendor/test_vendor_listing.py::test_the_text_has_name_condition_and_the_price_comprar_shows` |
| The seller can edit it and copy it with one tap. Vendor never posts anything. | `frontend/src/components/FindRow.test.tsx > "shows the text, lets the seller edit it and copies it as edited"`. Vendor has no code that posts anywhere; the endpoint only answers with text |

### 6. Get in

| Requirement | How it was checked |
|---|---|
| Only the admin can create an account, reset a password or disable an account. There is no public sign-up. | `gabox-api/tests/vendor/test_vendor_admin.py::test_a_seller_gets_403_on_all_of_it_and_nothing_changes`, and `gabox-api/tests/vendor/test_vendor_accounts.py::test_every_endpoint_but_login_and_the_trigger_needs_a_session` reads every route from the API, so a sign-up route would fail it |
| After 10 wrong passwords in 15 minutes, that account cannot log in for 15 minutes. | `gabox-api/tests/vendor/test_vendor_accounts.py::test_nine_wrong_passwords_do_not_lock_the_account`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_the_tenth_wrong_password_locks_the_account_for_15_minutes`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_wrong_passwords_older_than_15_minutes_do_not_count` |
| A disabled account loses access immediately. | `gabox-api/tests/vendor/test_vendor_admin.py::test_disabling_an_account_ends_its_session_at_once` |

### 7. Know that the search works

| Requirement | How it was checked |
|---|---|
| The search runs 3 times a day with nobody present. | `gabox-api/tests/vendor/test_vendor_search.py::test_one_day_of_the_schedule_runs_three_searches` proves the schedule logic. **Waiting for Gabriel:** one day of runs on the live app, from the "Fuentes" times or cron-job.org's history |
| If one site fails, the others still update, and the screen names the site and its last good read. | `backend/tests/test_search.py::test_a_failing_site_keeps_its_old_prices`, `backend/tests/test_search.py::test_any_error_in_a_site_is_a_failure_of_that_site_only`, `gabox-api/tests/vendor/test_vendor_api.py::test_sources_names_a_failed_site_and_its_last_good_read`, `frontend/src/pages/ComprarPage.test.tsx > "names a site that failed and its last good read"` |

### Other requirements

| Requirement | How it was checked |
|---|---|
| Running it costs $0 a month. | **Waiting for Gabriel:** Render, Neon and cron-job.org on free plans, with no card charge |
| Every screen is in Spanish and works from 360 px wide to a desktop. | By hand on the PC on 18 December 2026: every screen (Comprar with a product open, Precios, Mis compras with a purchase, Cuenta, Administrar) at 360, 768 and 1280 px. Nothing was wider than the window, every button and field was at least 44 px tall, and all text was in Spanish. Two things were fixed on the way: the listing box hid its price on a phone, and the name and "Salir" split across two lines on a desktop. Screenshots in `docs/screenshots/` |
| After the free server wakes up, which can take a minute, the main list loads in under 3 seconds. | **Waiting for Gabriel:** open Comprar on the live app after it has slept, and time the list once the server is awake |

## Security risks in design.md

| Risk | How it was checked |
|---|---|
| The repo is public | `python run.py check` runs gitleaks over the whole history, locally and in CI on every pull request. `.env`, `backups/` and `*.dump` are ignored by git |
| One seller reads another's data | `gabox-api/tests/vendor/test_vendor_purchases.py::test_each_endpoint_answers_404_for_another_sellers_data`, `gabox-api/tests/vendor/test_vendor_prices.py::test_another_sellers_price_is_404_and_stays`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_every_endpoint_but_login_and_the_trigger_needs_a_session` |
| Guessing passwords | `gabox-api/tests/vendor/test_vendor_accounts.py::test_the_tenth_wrong_password_locks_the_account_for_15_minutes`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_a_wrong_user_and_a_wrong_password_look_the_same`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_a_locked_account_looks_like_a_wrong_password` |
| Someone locks a seller out on purpose | Accepted for version 1. `gabox-api/tests/vendor/test_vendor_accounts.py::test_tries_during_a_lock_do_not_make_it_longer` and `gabox-api/tests/vendor/test_vendor_accounts.py::test_a_lock_touches_only_its_own_account` keep it to 15 minutes and one account |
| Bad text or links from the sites | React escapes all text. `frontend/src/format.test.ts > "keeps only https links"`, `frontend/src/pages/ComprarPage.test.tsx > "shows the flat phone fee, and no link that is not https"` |
| Requests forged by another site | `gabox-api/tests/vendor/test_vendor_accounts.py::test_login_gives_a_cookie_scripts_cannot_read` checks `SameSite`, `gabox-api/tests/vendor/test_vendor_accounts.py::test_a_change_from_another_site_is_refused` checks `Origin` |
| Someone triggers the search | `backend/tests/test_api.py::test_a_search_without_the_secret_is_refused`, `backend/tests/test_api.py::test_a_search_that_is_not_due_does_not_start` |
| Losing the database | `python run.py backup` (decision 030), `backend/tests/test_backup.py::test_the_password_goes_in_the_environment_never_in_the_arguments`. A backup was restored into an empty database on the PC on 18 December 2026 and the app worked against it |
