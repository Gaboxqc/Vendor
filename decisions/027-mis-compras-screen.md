# 027: Mis compras screen

18 December 2026

**Where a purchase is recorded.** In Comprar, each find's details end with "Lo compré": quantity (1), price paid per unit (the Amazon price to start) and date (today in Managua). Mis compras has no product search for now, so only a product listed in Comprar can be recorded. Chosen by Gabriel; a search can come later if it is missed.

**The list.** Mis compras is a header button between Precios and Cuenta. One line per purchase, newest first: name, date, units sold of bought and the cost per unit in grey, and the real profit so far, or "Sin ventas". Tapping it opens the price paid, shipping, the expected profit per unit, the expected profit for the units sold and the real profit, then its sales, the "Vendí una" form while units are left, and "Borrar compra", which asks first because it takes the sales with it.

**Losses.** Yellow is only for money earned, so a negative profit is plain text that says "Pérdida de $…".

**Dates** use the phone's date field, limited to today in Managua, matching the API's `date_in_future` check.
