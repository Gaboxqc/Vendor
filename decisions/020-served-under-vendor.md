# 020: Served at gabrielmayorga.dev/vendor

17 December 2026

Gabriel wants Vendor at `gabrielmayorga.dev/vendor`. His personal site runs on Vercel, so it gets two rewrites, `/vendor` and `/vendor/:path*`, that forward to the Render service without the `/vendor` part, the same way it already forwards other apps. The browser only ever sees Gabriel's domain, so the screens and the API still share one address and the login cookie stays first-party (decision 003). Moving the screens themselves to Vercel was rejected: two deploys, two addresses, and Vercel's free plan is for non-commercial use.

- The screens are built with base `/vendor/`, so they load their files and call the API under `/vendor/api`. `npm run dev` does the same, at `http://localhost:5173/vendor/`.
- Render has `PUBLIC_URL=https://gabrielmayorga.dev/vendor`. With it, the session cookie has path `/vendor`, so the other apps behind the same domain never receive it, and changes sent from that site's pages pass the same-site check. Vercel forwards with Render's own address as the host, so the check could not see it otherwise. The PC and the tests leave `PUBLIC_URL` unset.
- The personal site leaves its own security headers off `/vendor`, so every answer carries `X-Content-Type-Options`, `X-Frame-Options` and `Referrer-Policy` from Vendor.
- The plain Render address now serves only the API: its screens ask for files under `/vendor`. cron-job.org keeps calling it directly.
- A sleeping Render still takes about a minute. Vercel waits for it; if Vercel gives up, the screens already retry 502, 503 and 504 while the server wakes up.

Replaced on 18 December 2026 by decision 032: the screens moved to Vercel and the data to the Gabox API.
