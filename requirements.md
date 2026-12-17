# Vendor: requirements

Status: approved 16 December 2026.

## Problem

Buying tech on Amazon and selling it in Nicaragua makes money only when the local price is high enough to cover shipping and profit. Finding a discount is easy. Knowing what the product sells for here is hard, because most of those prices are on Facebook Marketplace, where programs may not read them.

Vendor finds the deals and reads the shops by itself, then tells each person which Marketplace prices are worth their time.

## Users

| User | What they do |
|---|---|
| Seller | Finds, buys and sells for their own account. Gabriel and his relatives |
| Admin | A seller who also creates accounts and edits shared settings. Only Gabriel |

Sellers are not technical. They use phones and computers. Each one runs a separate business with their own money.

## The buying rule

| Value | Amount | Status |
|---|---|---|
| Shipping | $7 per lb, exact weight. $35 for any phone | Confirmed |
| Taxes | None | Confirmed |
| Profit wanted | 25% of the money spent, and at least $15 | Confirmed |
| Selling price | 8% under the cheapest local price that counts | Confirmed, assumption to check against real sales |
| Cost of making a sale | $3 | Confirmed, assumption to check against real sales |
| Exchange rate | C$36.6243 per dollar | Official rate |

A local price counts if it is for a new product and is 30 days old or less.

**Maximum price = the lower of (selling price − $3) ÷ 1.25 and (selling price − $18), minus shipping.**

If Amazon costs that or less, the answer is Buy. If it costs more, Skip. With no local price that counts, the answer is Price needed.

## User stories

### 1. See what to buy

As a seller, I want a list of products worth buying now, so that I don't search for them.

- [ ] A $99 product of 1.2 lb with a cheapest local price of C$6,500 shows Buy, a maximum of $119.82 and a profit of $52.88.
- [ ] The same product at $130 shows Skip.
- [ ] A $200 phone with a cheapest local price of C$12,000 shows Buy and a maximum of $203.75.
- [ ] The list is ordered by profit, highest first.
- [ ] Each product shows the Amazon price, shipping, every local price with its date and link, and a link to the deal.
- [ ] Each seller sets how much money they have. It starts at $100. Anything that costs more than that, shipping included, is not in the list.
- [ ] An estimated weight says so. If the seller corrects it, the answer updates.
- [ ] A deal disappears when its end date passes, or 7 days after it was posted.

### 2. Trust the match

As a seller, I want to see which shop product was matched, so that I don't buy the wrong model.

- [ ] Deal and shop product match only if brand, model, version, storage and size agree. AirPods Pro 3 never match AirPods 3, a case, or "tipo AirPods".
- [ ] The seller can mark a match as wrong. It stops counting for everyone and does not come back.

### 3. Check the prices that matter

As a seller with limited time, I want a short list of prices to look up, so that each minute helps.

- [ ] The list has at most 20 deals with no local price that counts, best chance first.
- [ ] Each one shows the lowest local price that would make it a Buy, and a link that opens a Marketplace search for it.
- [ ] When the seller types a price, the answer appears without reloading the page.
- [ ] Every account sees that price, its date, and where it was seen. Nobody sees who typed it.

### 4. Record what I bought and sold

As a seller, I want to record purchases and sales, so that I know what I really earned.

- [ ] A purchase saves product, quantity, price paid and date.
- [ ] A sale saves price and date, and shows the real profit next to the expected one.
- [ ] After a seller's first sale of a product, their own last sale price replaces the local price for them.
- [ ] No account can read or change another account's purchases, sales or money, even by calling the API directly.

### 5. Write the listing

As a seller, I want a ready text for Marketplace, so that I only copy and paste.

- [ ] The text is in Spanish and has the product name, its condition and the price in córdobas.
- [ ] The seller can edit it and copy it with one tap. Vendor never posts anything.

### 6. Get in

As the admin, I want to control who has an account.

- [ ] Only the admin can create an account, reset a password or disable an account. There is no public sign-up.
- [ ] After 10 wrong passwords in 15 minutes, that account cannot log in for 15 minutes.
- [ ] A disabled account loses access immediately.

### 7. Know that the search works

As a seller, I want to know if the data is old, so that I don't trust bad numbers.

- [ ] The search runs 3 times a day with nobody present.
- [ ] If one site fails, the others still update, and the screen names the site and its last good read.

## Data sources

Tested from a GitHub server on 16 December 2026. All four allow these pages in robots.txt.

| Site | Gives | Result |
|---|---|---|
| DealNews | Amazon deals | Works |
| Siman | Prices and stock, 355 products in 4 sections | Works |
| Walmart Nicaragua | Prices and stock, 533 products in 4 sections | Works |
| Encuentra24 | Private ads | **Blocked.** Prices from here are typed by hand |

Vendor respects robots.txt, waits between pages, and never works around a block.

## Other requirements

- [ ] Running it costs $0 a month.
- [ ] Every screen is in Spanish and works from 360 px wide to a desktop.
- [ ] After the free server wakes up, which can take a minute, the main list loads in under 3 seconds.

## Out of scope for version 1

- Customer orders, deposits and WhatsApp messages
- Telegram or email messages, including password recovery by email
- Budget planner, CSV export, shipping stages
- Reading Marketplace, Encuentra24 or Amazon automatically
- Posting to Marketplace, or taking payments
- Shared businesses, public sign-up, other languages or countries
- Paid data such as Keepa, and price prediction with AI

## How we know it works

In the first 30 days of real use, at least 3 products are sold with $15 or more of real profit each. If not, the problem is the products or the prices, and we fix that before adding features.
