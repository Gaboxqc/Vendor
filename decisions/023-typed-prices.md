# 023: Typed prices

17 December 2026

**Table.** `typed_price` keeps the product, the price in córdobas, where it was seen, when it was typed and the account. Prices belong to the product, so they outlive a deal. Where it was seen is one of three choices, `marketplace`, `encuentra24` or `other_shop`, which the screen shows in Spanish: easier on a phone than free text, and nobody can write anything odd for others to read. Sellers type prices of **new** products only, and the screen says so; there is no new-or-used field, since used prices never count. The date is the day it was typed, in Managua, and the price counts for 30 days like a shop price. Chosen by Gabriel.

**Who sees what.** Every account sees a typed price in Comprar next to the shop prices, with its place and date. Nothing in any answer says who typed it. Only the seller who typed it gets `mine: true`, so the screen can offer to delete it. `DELETE /prices/{id}` deletes only your own; another seller's answers 404.

**Adding.** `POST /products/{id}/prices` needs a product with a live deal (404 otherwise), takes the price as text with a dot for cents (a comma is `price_looks_wrong`), and answers with the price and the rule's new answer. A product with no weight keeps the price and answers `weight_needed` until task 21. A price under 60% of the Amazon price in córdobas is `price_looks_low` (409) unless sent again with `confirm: true`, as design.md says.

**Price checks.** `GET /price-checks` lists up to 20 products with a live deal, a known weight and no price that counts. `rule.price_needed` works the rule backwards: the lowest price in córdobas, to the cent, that makes it a Buy; a test proves that a cent less is a Skip. "Best chance first" is the price needed divided by the Amazon price in córdobas, lowest first, since that is the easiest price to beat. Each check has a link to a Marketplace search for the product's name. Vendor only builds the link; it never reads Facebook.
