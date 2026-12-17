# 012: Reading DealNews

17 December 2026

Deals come from DealNews's RSS feeds: the Amazon electronics feed plus one search per product line we resell. Only Amazon deals with a price are kept. A free deal ($0) is left out too, because there is nothing to resell; any other price that is not above zero still fails the read. Title, price, post date and end date are fields in the feed. The usual price is not: it is read from a few phrases in the description ("down from $86", "the $50 list price", "$40 off"). When those phrases disagree, or the result is not above the price, it is left empty. Nothing decides Buy or Skip with it.

Every site is read through one `PoliteReader` (`app/sources/fetch.py`): robots.txt first, 2 seconds between requests, no redirects to other sites. robots.txt that answers anything but 200 or 404 stops the site. A page that cannot be read, or a feed that does not look like one, raises a `SourceError` naming the site, never an empty list. The feed is parsed with Python's own XML reader, which refuses entity expansion attacks, so `defusedxml` was not added. The tests read a real feed page saved on 17 December 2026, cut to 11 deals.
