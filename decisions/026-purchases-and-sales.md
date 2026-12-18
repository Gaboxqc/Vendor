# 026: Purchases and sales

17 December 2026

**Per unit.** A purchase keeps the price paid for **one** unit, with its quantity (1 to 99), so each sale, one row per unit, has its own real profit. Chosen by Gabriel.

**Frozen numbers.** Shipping and the expected profit are worked out with `rule.decide` when the purchase is recorded, using the price really paid and the local prices that count for the seller then, and kept. With no local price the expected profit is empty. A product with no weight answers `weight_needed` (409) until a seller gives one. A sale copies the exchange rate and the cost of a sale from the settings, so the admin changing them later never rewrites past profit. That adds a column design.md did not have; design.md now lists it. Chosen by Gabriel.

**Real profit** is `rule.real_profit`: price in córdobas over the rate, less the cost of the sale, shipping and the price paid. For the expected selling price it equals the expected profit, which a test checks.

**Dates.** Both take an optional day, today in Managua by default, never later than today (`date_in_future`), because sellers often record a sale after the fact. They are calendar days, not times.

**Limits.** A purchase cannot have more sales than units (`all_sold`, 409); the purchase row is locked while a sale is added. Deleting a purchase deletes its sales; deleting a sale makes the unit unsold again.

**Money available.** Recording a purchase or sale does not change the seller's money in Cuenta. They keep setting it themselves. Chosen by Gabriel.

**Privacy.** Every query takes the account from the session. Another seller's purchase or sale answers 404 on all five endpoints, which a test with two accounts proves.
