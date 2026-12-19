# 033: The portfolio dashboard login opens Vendor as admin

19 December 2026

Changes the "Login cookie" part of decision 032.

**Why.** After the move to the Gabox API, Gabriel could not log in to Vendor and had no easy way to reset his password. StatPitch already counts his portfolio dashboard login as its top account, so he asked for Vendor to do the same.

**How.**
- The screens call the Gabox API's own address, `https://api.gabrielmayorga.dev/vendor/api/...`, with `credentials: "include"`. The address is set in `frontend/.env.production`. In development and tests they still call `/vendor/api/...`, which Vite forwards. The browser sends the dashboard's cookie only to the API's own address, so calls through the personal site's rewrite could never carry it.
- The API is on another address of the same site, `gabrielmayorga.dev`. Its cookies are first-party, and the Gabox API's CORS setting already allows `www.gabrielmayorga.dev` with credentials.
- With no Vendor login, a live dashboard session counts as Vendor's admin. The Vendor admin account with the same username stands for it, and it is created the first time. A seller with that name never becomes admin. A Vendor login in the same browser still wins.
- Sellers keep their own Vendor accounts. Vendor's checks on where a change comes from do not change.
- `python -m scripts.vendor_admin <username>` in `gabox-api` creates an admin or sets a new password, for when no one can log in.
