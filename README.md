# NYE in Brisbane

An independent guide to New Year's Eve in Brisbane: a live countdown (to midnight AEST, UTC+10), an events directory with filters, a Brisbane River fireworks vantage points map, a planning guide, and a paid **List your event** page ($450 + GST, or $1,950 + GST for Top 6).

It uses the same design, page structure and components as NYE in Sydney, so the city sites read as one brand.

## How it works

- `data/events.json`: every listing (name, venue, suburb, area, categories, price, inclusions, booking URL, `featured`).
- `src/style.css`, `src/main.js`: the design, the countdown, the fireworks animations, the hour-by-hour night story, the directory filters, the Leaflet vantage map and the listing form.
- `src/img/`: freely licensed Brisbane photos from Wikimedia Commons (WebP, 960px and large). Credits are in `PHOTOS` in `build.py` and in the footer.
- `src/og.jpg`: the social share image (a screenshot of the generated `og.html` at 1200x630).
- `build.py`: generates the full static site into `docs/`.

```bash
python3 build.py                     # rebuild docs/
cd docs && python3 -m http.server    # preview at http://localhost:8000
```

`build.py` generates:

- Home page: photo hero with countdown, area marquee, featured rail, "pick your kind of night", filterable directory, hour-by-hour night story, vantage teaser and FAQ
- Category landing pages: dinners, cruises, parties and family
- Vantage points page with a Leaflet map
- About page
- Planning guide: times, transport, road closures and accessibility
- List-your-event page with the $450 + GST and $1,950 + GST Top 6 offers and a short intake form (email or WhatsApp)
- One SEO page per event, with `Event` schema
- `sitemap.xml`, `robots.txt`, `404.html` and the OG image

## Before going live: edit `CONFIG` in `build.py`

| Key | What to set |
| --- | --- |
| `site_url` | `https://nyeinbrisbane.com` (used for canonical URLs, the sitemap and OG tags) |
| `contact_email` | `aj@metatapdigital.com`: the inbox for listing requests |
| `form_endpoint` | `https://formsubmit.co/ajax/aj@metatapdigital.com`: emails each listing request to that inbox |
| `payment_link` | A Stripe Payment Link for $450 + GST. After the form saves, the buyer is redirected here with their email prefilled |

The first submission triggers a one-time FormSubmit activation email to `aj@metatapdigital.com`. Click the link in it, and every request after that arrives as a formatted email. Until `payment_link` is set, submitters see a thank-you message and you send them an invoice.

## Listing data

Listings were researched in October 2026. Where a venue hasn't published 2026 pricing yet, `price_text` shows the 2025 price marked "TBC" (or "TBA"). Re-check these as venues release NYE 2026 details and update `data/events.json`. Fireworks times in the copy (7:45pm family show and midnight, about 10 minutes each; drone shows at 9pm and 11pm in 2025) follow Brisbane City Council's most recent program; update `FAQ` and `TIMELINE` in `build.py` once Council confirms the 2026 program.

## Adding a paid listing

Add an entry to `data/events.json`. Set `"featured": true` if you want it pinned to the top with a badge. Then run `python3 build.py` and deploy.

## Deploying (Vercel)

`vercel.json` tells Vercel to serve the pre-built `docs/` folder. No build step runs, so always run `python3 build.py` and commit `docs/` before pushing.

1. On vercel.com, choose **Add New → Project**, import the `nyeinbrisbane` repository and click **Deploy**. No settings need changing.
2. Under **Project → Settings → Domains**, add `nyeinbrisbane.com` and `www.nyeinbrisbane.com`, then set the DNS records Vercel shows at your registrar (usually an A record `76.76.21.21` for the apex and a CNAME `cname.vercel-dns.com` for `www`). `vercel.json` already redirects `www` to the apex.
3. Every push to the production branch redeploys the site automatically.

After launch, submit `https://nyeinbrisbane.com/sitemap.xml` in Google Search Console.

To regenerate `og.png`, open `docs/og.html` at 1200×630 and screenshot it.
