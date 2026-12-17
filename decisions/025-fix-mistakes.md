# 025: Fixing mistakes

17 December 2026

Products and matches are shared, so any seller can fix them, and a fix counts for everyone. Nothing records who made it.

**Weight.** `PATCH /products/{id}` takes pounds from the Amazon page as text, above 0 and up to 200, with at most two decimals (`weight_looks_wrong` otherwise; a comma is refused). It is saved with `weight_source` "seller" and replaces any estimate from decision 015. The search never writes weights, so a corrected weight survives every search. In Comprar, the shipping line has "Corregir peso"; the field starts empty when the weight is only an estimate. A product with no weight and no estimate for its kind used to show up nowhere. Now it comes last in `GET /price-checks`, with shipping and the price needed empty, and Precios shows it as "Falta el peso" with a weight field. Once the weight is saved, Precios reloads and the product asks for its price.

**Matches.** `POST /products/{id}/matches/{item_id}/reject` sets `rejected` on the match (404 if there is no such match; again changes nothing). A rejected match stops counting for everyone at once. The search already keeps rejected matches and never re-adds them (task 11), and a test now proves it from the API: reject, search again on the saved pages, still rejected. There is no way to undo a rejection in version 1, so Comprar asks "¿Seguro? Este precio deja de contar para todos y no vuelve." before sending it. Only shop prices can be rejected; a typed price is not a match.

**Typed prices.** In Comprar, a seller's own typed prices say "tu precio" and have "Borrar mi precio", using `DELETE /prices/{id}` from task 19.
