# 029: Listing text

18 December 2026

**What it says.** `GET /products/{id}/listing` answers `{"product_id", "text"}` with three lines in Spanish: the product's name, "Nuevo, sellado." and "Precio: C$5,980". Only what Vendor knows for sure goes in. Chosen by Gabriel.

**Which price.** The seller's own selling price, the one Comprar shows: their last sale if they have one (decision 028), else 8% under the cheapest local price that counts. `rule.selling_price` works it out, and `rule.decide` uses the same function, so the two never differ. It is rounded to the cent like Comprar, then down to whole córdobas, since Marketplace takes whole numbers. Chosen by Gabriel. It needs no live deal, because a seller lists what they already bought. With no price that counts, the answer is 404 `no_price`.

**On screen.** Comprar shows the text under "Ver la oferta" when a product opens, in a field the seller can edit, and "Copiar" copies it as it is, edits included. Where a browser refuses the clipboard, the text is selected so a long press copies it. Edits are thrown away when the product closes; keeping them would need a table. Chosen by Gabriel. Vendor never posts anything.
