# 013: Reading Siman and Walmart

17 December 2026

Both shops run the same catalogue system, so one reader (`app/sources/shops.py`) reads both through the `PoliteReader` from decision 012: 4 sections each, 50 products a page, until a page comes back short. A version counts only if the shop says it is available, has units and has a price above zero. The shops write C$10,000,000 on versions they have not priced, sometimes with units in stock, so any price from C$1,000,000 up is treated as no price.

Siman puts several versions under one product, and the product's name may not say the storage (one Galaxy A57 has 128 GB and 256 GB). So the title is the product's name plus any storage only the version's name says. Joining the whole version name was rejected: it adds colors and screen sizes that break the matching key. Versions with the same title (colors) become one item at the lowest price.

The tests read real pages saved on 17 December 2026, cut to 4 and 5 products and to the fields the reader uses, with their values unchanged.
