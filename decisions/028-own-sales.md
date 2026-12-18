# 028: Learning from own sales

18 December 2026

**What changes.** Once a seller has sold a product, their own last sale price is the selling price for them in place of every local price, shop or typed. "Last" is the latest sale day, and of one day the last recorded. It is passed to `rule.decide` as `own_sale_nio`, so the rule still lives only in `rule.py`.

**As it is.** The price is used without the 8% under the cheapest: that discount is for beating other sellers, and this price really happened. Chosen by Gabriel.

**No expiry.** It has no 30-day limit like local prices. It counts until the seller sells again or deletes that sale; deleting it brings the local prices back. Chosen by Gabriel.

**Where it counts.** `GET /finds` (a sold product shows even with no local price, with `own_sale` saying which sale), `GET /price-checks` (a sold product leaves that seller's list), the answer of `POST /products/{id}/prices`, and the expected profit of a new purchase. Other sellers never see it and keep the normal local prices; a test with two sellers proves the maximum changes for one only.

**On screen.** Comprar says "según tu última venta" and shows the sale above the local prices, which stay listed so a wrong match can still be marked. The profit line is solid, since the price is real. Recording or deleting a sale reloads Comprar and Precios.
