# 011: Matching by product key, with plain rules

17 December 2026

`matching.py` turns every deal and shop title into a key of brand, model, version, storage and size, and two products match only if the keys are equal. A title that names an accessory, a used or refurbished item, a copy ("tipo"), a bundle or several products gets no key, and neither does one with two brands, two storages or two sizes. A part written on one side and missing on the other is no match. If both titles say what kind of thing they are (earbuds, headphones, speaker, phone...) and disagree, there is no match either. Colors, filler words and the Spanish or English way of writing things are ignored.

Fuzzy scoring and a library were rejected: a score always matches something at some threshold, and a wrong match costs money while a missed one costs nothing. The price is that typos in shop titles ("Vive Beam", "on ea") lose the match. The tests read real titles saved on 17 December 2026 in `backend/tests/data/`, collected once by `spikes/collect_titles.py`.
