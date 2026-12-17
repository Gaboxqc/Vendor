# 024: Precios screen

17 December 2026

A Precios button in the header, between Comprar and Cuenta, for every seller. The screen lists `GET /price-checks`: each product with its Amazon price and shipping, "Precio necesario: C$… o más", a link to a Marketplace search and a link to the deal. The price needed is not yellow, since yellow means money earned and nothing else.

Each product has a price field in córdobas, a choice of Marketplace, Encuentra24 or Otra tienda, and the note "Solo precios de productos nuevos". A leading "C$" is dropped; a comma is not guessed at, since it can be a thousands mark or a decimal point, so the screen asks for the price without commas and sends nothing. After saving, the answer from the `POST` shows in place of the form, with no reload: the profit in yellow for a Buy, "No conviene" with the highest Amazon price that would work, or that the weight is missing. "Deshacer" deletes the price just typed and brings the form back.

`price_looks_low` turns into a question, "¿Seguro? Es menos del 60% del precio en Amazon", with "Sí, guardar", which sends the same price with `confirm`, and "Corregir", which goes back to the field.

After a price is saved or undone, Comprar loads again the next time it opens. The list of checks is marked old but not reloaded at once, so the answered product stays on screen; the next visit to Precios leaves it out.
