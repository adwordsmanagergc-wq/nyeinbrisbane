#!/usr/bin/env python3
"""Static site generator for NYE in Brisbane.

Edit data/events.json (and the CONFIG block below), then run:
    python3 build.py
The complete site is written to ./docs, which Vercel serves as-is (see vercel.json).
"""
import hashlib
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

# --------------------------------------------------------------------------------------
# CONFIG: change these before going live
# --------------------------------------------------------------------------------------
CONFIG = {
    "site_name": "NYE in Brisbane",
    "site_url": "https://nyeinbrisbane.com",  # your live domain, no trailing slash
    "contact_email": "aj@metatapdigital.com",
    "listing_price": 450,                     # AUD, + GST
    "top6_price": 1950,                       # AUD, + GST, Top 6 featured placement
    # Listing submissions are emailed to contact_email via FormSubmit (no account needed;
    # the first submission sends a one-time activation email to that inbox).
    "form_endpoint": "https://formsubmit.co/ajax/aj@metatapdigital.com",
    # Stripe Payment Link (or similar) for the $450 + GST listing fee. While it still contains
    # "YOUR_", submitters see a thank-you message and you email them an invoice instead.
    "payment_link": "https://buy.stripe.com/YOUR_PAYMENT_LINK",
    "year": 2026,
    "next_year": 2027,
}

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
EVENTS = json.loads((ROOT / "data" / "events.json").read_text())
TODAY = date.today().isoformat()
Y, NY = CONFIG["year"], CONFIG["next_year"]
URL = CONFIG["site_url"]
P = CONFIG["listing_price"]
T6 = f"{CONFIG['top6_price']:,}"
# Content hashes for cache busting: the CSS/JS URLs change whenever the files do.
VER = {f: hashlib.md5((ROOT / "src" / f).read_bytes()).hexdigest()[:10] for f in ("style.css", "main.js")}

CATEGORY_LABELS = {
    "party": "Parties",
    "dining": "Dinners",
    "fine-dining": "Fine dining",
    "cruise": "Cruises",
    "rooftop": "Rooftops",
    "river": "Riverfront",
    "family": "Family-friendly",
    "budget": "Under $250",
    "vantage": "Ticketed vantage points",
    "free": "Free",
    "bayside": "Bayside",
}
AREAS = sorted({e["area"] for e in EVENTS})

NAV = [
    ("/#directory", "Events"),
    ("/new-years-eve-dinner-brisbane/", "Dinners"),
    ("/new-years-eve-cruises-brisbane/", "Cruises"),
    ("/new-years-eve-parties-brisbane/", "Parties"),
    ("/brisbane-fireworks-vantage-points/", "Vantage points"),
    ("/plan-your-night/", "Plan"),
]

# Photography: Wikimedia Commons, freely licensed. Resized to WebP in src/img.
PHOTOS = {
    "nye": {
        "file": "brisbane-new-year-2017", "w": 1600, "h": 1358,
        "alt": "New Year's Eve fireworks bursting over the Brisbane CBD and the Brisbane River at midnight",
        "credit": "Mike's Birds", "license": "CC BY-SA 2.0", "license_url": "https://creativecommons.org/licenses/by-sa/2.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Happy_New_Year_from_Brisbane,_Australia_(32012277585).jpg",
    },
    "blue": {
        "file": "story-bridge-fireworks-2009", "w": 1600, "h": 1067,
        "alt": "A curtain of blue and white fireworks over the Story Bridge, reflected in the Brisbane River",
        "credit": "pauls parking", "license": "CC BY 2.0", "license_url": "https://creativecommons.org/licenses/by/2.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Brisbane_Riverfire_2009_Bridge.jpg",
    },
    "bridge": {
        "file": "story-bridge-nye-2004", "w": 1600, "h": 1058,
        "alt": "The Story Bridge lit up at dusk on New Year's Eve, with the Brisbane skyline reflected in the river",
        "credit": "Sheba_Also", "license": "CC BY-SA 2.0", "license_url": "https://creativecommons.org/licenses/by-sa/2.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Story_Bridge_New_Years_Eve%2B_(109780665).jpg",
    },
    "red": {
        "file": "story-bridge-fireworks-2012", "w": 1600, "h": 1067,
        "alt": "Red and gold fireworks over the Story Bridge and the Brisbane River",
        "credit": "Andrew Mercer", "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "source": "https://commons.wikimedia.org/wiki/File:Brisbane_Riverfire_2012_Festival_fireworks_on_Story_Bridge_(IMG7323).jpg",
    },
}
CAT_PHOTO = {"cruise": "blue", "dining": "bridge", "fine-dining": "bridge", "party": "red", "vantage": "nye"}


def j(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")


def money(n):
    return "Free" if n == 0 else f"${n:,.0f}"


def icon(name):
    return f'<i class="ph ph-{name}" aria-hidden="true"></i>'


ARROW = icon("arrow-right")


def img(key, cls="", sizes="100vw", eager=False):
    p = PHOTOS[key]
    f = p["file"]
    load = 'fetchpriority="high" loading="eager"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img class="{cls}" src="/img/{f}-1920.webp" srcset="/img/{f}-960.webp 960w, /img/{f}-1920.webp {p["w"]}w" '
            f'sizes="{sizes}" width="{p["w"]}" height="{p["h"]}" alt="{escape(p["alt"])}" {load}>')


def words(text, accent=None, start=0):
    """Wrap each word for the staggered headline reveal. `accent` words get the gold colour."""
    out, i = [], start
    for w in text.split():
        cls = ' class="accent"' if accent and w in accent else ""
        out.append(f'<span class="w"><span{cls} style="--i:{i}">{escape(w)}</span></span>')
        i += 1
    return " ".join(out)


def countdown(size="lg", label=None):
    units = [("d", "days"), ("h", "hrs"), ("m", "min"), ("s", "sec")]
    inner = "".join(
        f'<div class="cd-u"><span class="cd-n" data-u="{k}">00</span><span class="cd-l">{v}</span></div>'
        for k, v in units
    )
    lab = f'<p class="cd-cap">{label}</p>' if label else ""
    return (f'<div class="cd cd--{size}"><div class="cd-row" data-countdown role="timer" '
            f'aria-label="Countdown to midnight, New Year\'s Eve {Y} in Brisbane">{inner}</div>{lab}</div>')


def deadline():
    return f'<p class="cd-deadline">{icon("clock")} Midnight AEST, Thursday 31 December {Y}</p>'


# --------------------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------------------
def layout(path, title, description, body, schema=None, og_type="website", active=None, head_extra="", og_image=None):
    canonical = URL + path
    schemas = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": CONFIG["site_name"],
            "url": URL + "/",
            "potentialAction": {
                "@type": "SearchAction",
                "target": URL + "/?q={search_term_string}#directory",
                "query-input": "required name=search_term_string",
            },
        }
    ] if path == "/" else []
    schemas += schema or []
    cur = ' aria-current="page"'
    nav = "".join(f'<li><a href="{h}"{cur if h == (active or path) else ""}>{t}</a></li>' for h, t in NAV)
    ld = "".join(f'<script type="application/ld+json">{j(s)}</script>' for s in schemas)
    og = og_image or f"{URL}/og.jpg"
    credits = " ".join(
        f'<a href="{p["source"]}" rel="noopener" target="_blank">Photo: {escape(p["credit"])}</a> '
        f'(<a href="{p["license_url"]}" rel="noopener license" target="_blank">{p["license"]}</a>), resized.'
        for p in PHOTOS.values()
    )
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="AU-QLD"><meta name="geo.placename" content="Brisbane">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{CONFIG['site_name']}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{og}"><meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">
<meta name="theme-color" content="#080a10">
<script>document.documentElement.classList.add("js")</script>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Geist:wght@400..600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/@phosphor-icons/web@2.1.1/src/regular/style.css">
{head_extra}
<link rel="stylesheet" href="/style.css?v={VER['style.css']}">
{ld}
<script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
<script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav" data-nav><div class="wrap nav-in">
<a class="logo" href="/" aria-label="NYE in Brisbane, home">NYE <span>in</span> Brisbane</a>
<nav aria-label="Main"><ul id="menu">{nav}</ul></nav>
<a class="btn btn-gold btn-sm nav-cta" href="/list-your-event/">List your event</a>
<button class="menu-btn" aria-label="Open menu" aria-expanded="false" aria-controls="menu">{icon("list")}</button>
</div></header>
<main id="main">
<div class="nav-sentinel" aria-hidden="true"></div>
{body}
</main>
<footer class="foot"><div class="wrap">
<div class="foot-grid">
<div class="foot-brand"><a class="logo" href="/">NYE <span>in</span> Brisbane</a>
<p>The independent guide to New Year's Eve {Y} in Brisbane: fireworks vantage points, river cruises, dinners and parties in one place.</p>
{countdown("sm")}</div>
<div><h2 class="foot-h">Explore</h2><ul>
<li><a href="/#directory">All NYE events</a></li><li><a href="/new-years-eve-dinner-brisbane/">NYE dinners</a></li>
<li><a href="/new-years-eve-cruises-brisbane/">NYE cruises</a></li><li><a href="/new-years-eve-parties-brisbane/">NYE parties</a></li>
<li><a href="/family-new-years-eve-brisbane/">Family NYE</a></li></ul></div>
<div><h2 class="foot-h">Plan</h2><ul>
<li><a href="/brisbane-fireworks-vantage-points/">Vantage points map</a></li><li><a href="/plan-your-night/">Fireworks times</a></li>
<li><a href="/plan-your-night/#transport">Transport</a></li><li><a href="/#faq">FAQ</a></li></ul></div>
<div><h2 class="foot-h">Venues</h2><ul>
<li><a href="/list-your-event/">List your event, ${P} + GST</a></li>
<li><a href="/about/">About NYE in Brisbane</a></li>
<li><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></li></ul></div>
</div>
<p class="fine">NYE in Brisbane is an independent guide and is not affiliated with Brisbane City Council, South Bank Corporation or the Lord Mayor's New Year's Eve Fireworks. Prices and details are supplied by venues or based on published information and may change. Where a {Y} price isn't published yet, we show the most recent price and mark it TBC. Always confirm with the venue before booking. We acknowledge the Turrbal and Jagera peoples, the Traditional Custodians of the land and waters of Meanjin (Brisbane). © {Y} {CONFIG['site_name']}.</p>
<p class="fine credits">Photography via Wikimedia Commons. {credits}</p>
</div></footer>
<div class="grain" aria-hidden="true"></div>
<script src="/main.js?v={VER['main.js']}" defer></script>
</body>
</html>"""


def hero(photo, h1, sub, ctas, aside="", kind="full", crumbs="", pos="center"):
    return f"""<section class="hero hero--{kind}" data-hero style="--pos:{pos}">
<div class="hero-media">{img(photo, "hero-img", eager=True)}</div>
<canvas class="fx" data-fireworks aria-hidden="true"></canvas>
<div class="hero-shade" aria-hidden="true"></div>
<div class="wrap hero-grid">
<div class="hero-copy">{crumbs}<h1>{h1}</h1><p class="hero-sub reveal" style="--i:6">{sub}</p>
<div class="hero-ctas reveal" style="--i:7">{ctas}</div></div>
{f'<div class="hero-aside reveal" style="--i:8">{aside}</div>' if aside else ''}
</div></section>"""


# --------------------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------------------
def card(e, i):
    cats = " ".join(e["categories"])
    search = " ".join([e["name"], e["venue"], e["suburb"], e["area"], " ".join(e["categories"]), e["blurb"]]).lower()
    tags = "".join(f"<li>{CATEGORY_LABELS.get(c, c)}</li>" for c in e["categories"][:2])
    price = e["price_from"]
    price_html = (
        "<b>Free</b><span>ticket required</span>" if price == 0
        else f"<b>{money(price)}</b><span>from, per person</span>" if price
        else "<b>TBA</b><span>see venue</span>"
    )
    loc = e["suburb"] if e["suburb"] in e["area"] else f'{e["suburb"]}, {e["area"]}'
    rank = 2 if e.get("priority") else 1 if e.get("featured") else 0
    label = '<span class="ev-feat ev-prio">Priority</span>' if e.get("priority") else '<span class="ev-feat">Featured</span>' if e.get("featured") else ""
    return f"""<article class="ev reveal{' is-prio' if e.get('priority') else ' is-feat' if e.get('featured') else ''}" style="--i:{i % 6};view-transition-name:ev-{e['slug']}" data-cats="{cats}" data-area="{escape(e['area'])}" data-price="{price if price is not None else ''}" data-featured="{rank}" data-order="{i}" data-search="{escape(search)}">
<div class="ev-top"><span class="ev-loc">{icon("map-pin")} {escape(loc)}</span>{label}</div>
<h3><a class="ev-link" href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p>{escape(e['blurb'])}</p>
<ul class="ev-tags"><li class="ev-fw">{icon("sparkle")} {escape(e['fireworks'])}</li>{tags}</ul>
<div class="ev-foot"><div class="ev-price">{price_html}</div>
<a class="btn btn-gold btn-sm ev-book" href="{e['url']}" target="_blank" rel="noopener sponsored">Book {icon("arrow-up-right")}</a></div>
</article>"""


def directory(events, heading, sub, show_filters=True, anchor="directory"):
    used = []
    for e in events:
        for c in e["categories"]:
            if c not in used:
                used.append(c)
    order = [c for c in CATEGORY_LABELS if c in used]
    chips = '<button class="chip" data-cat="all" aria-pressed="true">All</button>' + "".join(
        f'<button class="chip" data-cat="{c}" aria-pressed="false">{CATEGORY_LABELS[c]}</button>' for c in order
    )
    areas = '<option value="all">All areas</option>' + "".join(
        f'<option>{escape(a)}</option>' for a in AREAS if any(e["area"] == a for e in events)
    )
    filters = f"""<div class="dir-tools">
<label class="search">{icon("magnifying-glass")}<span class="sr">Search events</span><input id="q" type="search" placeholder="Search venue, suburb or vibe" autocomplete="off"></label>
<label class="sel"><span class="sr">Filter by area</span><select id="area">{areas}</select>{icon("caret-down")}</label>
<label class="sel"><span class="sr">Sort</span><select id="sort"><option value="featured">Featured first</option><option value="low">Price, low to high</option><option value="high">Price, high to low</option></select>{icon("caret-down")}</label>
</div>
<div class="chips" role="group" aria-label="Filter by type">{chips}</div>
<p class="count" aria-live="polite"></p>""" if show_filters else ""
    cards = "".join(card(e, i) for i, e in enumerate(events))
    return f"""<section class="sec" id="{anchor}" data-directory><div class="wrap">
<div class="sec-head split"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
{filters}
<div class="ev-grid">{cards}</div>
<p class="empty">No events match that search. Try another filter, or <a href="/list-your-event/">list yours</a>.</p>
</div></section>"""


def list_band():
    return f"""<section class="sec sec--tight"><div class="wrap"><div class="band reveal">
<div><h2>Selling NYE tickets in Brisbane?</h2><p>October to December is when Brisbane plans its New Year's Eve. Be in front of them for ${P} + GST, no commission.</p></div>
<a class="btn btn-ink" href="/list-your-event/">List your event {ARROW}</a></div></div></section>"""


def item_list(events, name):
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(events),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{URL}/events/{e['slug']}/", "name": e["name"]}
            for i, e in enumerate(events)
        ],
    }


def breadcrumbs(*pairs):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": URL + p} for i, (n, p) in enumerate(pairs)
        ],
    }


def crumb_html(*pairs):
    parts = [f'<a href="{p}">{escape(n)}</a>' for n, p in pairs[:-1]] + [f'<span aria-current="page">{escape(pairs[-1][0])}</span>']
    return f'<nav class="crumbs reveal" aria-label="Breadcrumb">{" / ".join(parts)}</nav>'


# --------------------------------------------------------------------------------------
# Content: FAQ, timeline, vantage points
# --------------------------------------------------------------------------------------
FAQ = [
    (f"What time are the Brisbane New Year's Eve fireworks in {Y}?",
     f"Brisbane has two main fireworks shows over the Brisbane River on Thursday 31 December {Y}. Brisbane City Council's program has a family-friendly show at 7:45pm and the signature show at midnight to welcome {NY}, each running for about 10 minutes from barges on the river and the rooftop of The Star, across four precincts: South Bank, Queen's Wharf, Howard Smith Wharves and the Riverside Centre. In 2025 Council also added drone shows at 9pm and 11pm. Council confirms the final {Y} program closer to the night, so check before you go."),
    ("Where is the best place to watch the Brisbane fireworks?",
     "South Bank Parklands is the official hub. Clem Jones Promenade, Riverside Green, the Cultural Forecourt and River Quay are the recommended spots. Other popular free vantage points are the Kangaroo Point Cliffs, the City Botanic Gardens, Captain Burke Park under the Story Bridge, the Eagle Street riverwalk, Wilson Outlook Reserve and, for a full skyline panorama, the Mt Coot-tha Lookout. For a guaranteed spot, book a riverfront dinner, party or <a href=\"/new-years-eve-cruises-brisbane/\">NYE cruise</a>."),
    ("Are the Brisbane NYE fireworks free to watch?",
     "Yes. The Lord Mayor's New Year's Eve Fireworks at South Bank are free and you don't need a ticket. South Bank has bag checks and a banned-items list (glass, alcohol, sharp items, unsealed drinks, scooters, bikes, pets, marquees and large structures). Queen's Wharf also had free, limited-capacity viewing in 2025 on a first-in basis."),
    ("How much does a New Year's Eve cruise on the Brisbane River cost?",
     "Published 2026 prices start at about $200 for an early fireworks cruise and run to about $240 to $300 per adult for midnight cruises with food and drinks. MV Lady Brisbane offers child tickets, while most other NYE cruises are 18+. Boats sell out, so book early. See our <a href=\"/new-years-eve-cruises-brisbane/\">Brisbane NYE cruises</a> list."),
    ("Where can I have dinner with a fireworks view in Brisbane?",
     "Howard Smith Wharves (Stanley, Greca, Yoko, Ciao Papi and Felons), River Quay at South Bank (OTTO, The Jetty, River Quay Fish and Popolo) and the Eagle Street riverfront (Blackbird, Supernormal and Babylon) all sit right on the river. Early sittings run from about $99 to $215pp and are cheaper than late sittings. See our <a href=\"/new-years-eve-dinner-brisbane/\">NYE dinners in Brisbane</a> list."),
    ("What time should I arrive at a free vantage point?",
     "In 2025 the fenced South Bank area opened at 9am, and the best riverfront spots fill through the afternoon. Areas close once they reach capacity, and in 2025 the area around the Brisbane sign at the Cultural Forecourt was closed. Kangaroo Point Cliffs and the City Botanic Gardens are popular too, so arrive by late afternoon for a good patch of grass."),
    ("Is there free public transport on New Year's Eve in Brisbane?",
     "In 2024 and 2025 all Translink buses, trains, ferries and trams were free from 8pm on New Year's Eve until 5:30am on New Year's Day, with extra trains between and after the fireworks. Ferries pause while the fireworks are on, and some terminals close for the night (QUT Gardens Point closed from 4pm in 2024). Check translink.com.au for the official 2026 arrangements closer to the date."),
    ("Can I bring alcohol to the Brisbane fireworks?",
     "Not to South Bank. South Bank Parklands is an alcohol-free site on New Year's Eve, except for people dining in a licensed restaurant or bar. Drinking in public places is generally not allowed in Queensland, and glass is banned at South Bank. If you want a drink with your fireworks, book a licensed venue, party or cruise."),
    ("What are the best family-friendly NYE options in Brisbane?",
     "The 7:45pm fireworks at South Bank are made for families, so you can see a full show and be home before midnight. Family-friendly bookings include the early sittings at OTTO, Stanley, Ciao Papi and The Jetty, River Quay Fish's kids pricing, the MV Lady Brisbane cruise (children 4 to 17), the Story Bridge Adventure Climb's early family climb and the RQYS Family Night in Manly."),
    ("Is NYE in Brisbane the official Brisbane New Year's Eve website?",
     "No. NYE in Brisbane is an independent guide and event directory. The official event is the Lord Mayor's New Year's Eve Fireworks, produced by Brisbane City Council at South Bank. We bring together official vantage-point information and bookable dinners, cruises and parties so you can plan the whole night in one place."),
    ("How do I list my New Year's Eve event on NYE in Brisbane?",
     f"It's a one-off ${P} + GST fee with no commission, or ${T6} + GST for a Top 6 featured spot. Your event gets its own optimised page, a place in our directory and category pages, and a direct link to your booking page. <a href=\"/list-your-event/\">List your event here</a>."),
]


def faq_block(items, heading, sub):
    qs = "".join(
        f'<details class="reveal" style="--i:{i % 6}"><summary>{escape(q)}{icon("plus")}</summary><div class="ans"><p>{a}</p></div></details>'
        for i, (q, a) in enumerate(items)
    )
    return f"""<section class="sec" id="faq"><div class="wrap faq-grid">
<div class="faq-side"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
<div class="faq">{qs}</div></div></section>"""


def faq_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items
        ],
    }


# (label, description, sky 0 day / 1 dusk / 2 night / 3 midnight, burst: "", "family", "midnight")
TIMELINE = [
    ("Morning", "The fenced South Bank viewing area opens (9am in 2025). Bring water, hats and sunscreen: it's usually a hot day.", 0, ""),
    ("Afternoon", "Road closures start around South Brisbane and Kangaroo Point from about 4pm, then CBD streets from 5pm. Riverside venues open their doors.", 0, ""),
    ("Early evening", "Early dinner sittings and family sessions start along the river at South Bank, Howard Smith Wharves and Eagle Street.", 1, ""),
    ("7:45pm", "The family fireworks. About 10 minutes over the Brisbane River, made for kids and early nights.", 2, "family"),
    ("8:00pm", "Free Translink travel started at 8pm in 2024 and 2025, and ran until 5:30am on New Year's Day.", 2, ""),
    ("9pm and 11pm", "In 2025, drone shows lit up the sky over South Bank and Queen's Wharf between the two fireworks displays.", 2, ""),
    ("Midnight", f"The midnight fireworks. About 10 minutes from barges on the river and the rooftop of The Star to welcome {NY}, with Howard Smith Wharves firing beside the Story Bridge.", 3, "midnight"),
    ("After midnight", "Extra trains and ferries take the crowds home. Roads reopen around 2am. Allow plenty of time and stay hydrated.", 2, ""),
]


def night_story(heading, sub):
    steps = "".join(
        f'<li class="step" data-step data-sky="{sky}" data-burst="{burst}" data-clock="{escape(t)}"><h3>{escape(t)}</h3><p>{escape(d)}</p></li>'
        for t, d, sky, burst in TIMELINE
    )
    return f"""<section class="sec night" id="night"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">{heading}</h2><p class="reveal" style="--i:1">{sub}</p></div>
<div class="night-grid">
<div class="stage" aria-hidden="true">
<div class="sky sky-0"></div><div class="sky sky-1"></div><div class="sky sky-2"></div><div class="sky sky-3"></div>
<canvas class="fx" data-fireworks="story"></canvas>
<div class="stage-clock" data-stage-clock>Morning</div>
<div class="stage-water"></div>
</div>
<ol class="steps">{steps}</ol>
</div></div></section>"""


# name, area, view, entry type, note, lat, lng
VANTAGE = [
    ("Clem Jones Promenade and Riverside Green", "South Bank", "Front row to the river", "free", "Official hub. Alcohol-free site with bag checks", -27.4790, 153.0236),
    ("Cultural Forecourt and River Quay", "South Bank", "City skyline across the river", "free", "Recommended by South Bank. Brisbane sign area closed in 2025", -27.4737, 153.0206),
    ("Kangaroo Point Cliffs", "Kangaroo Point", "Elevated view of the CBD and river", "free", "Hugely popular. Arrive by late afternoon", -27.4760, 153.0337),
    ("Queen's Wharf", "Brisbane City", "Right on the river", "check", "Free but limited capacity, first in, in 2025", -27.4722, 153.0228),
    ("City Botanic Gardens", "Brisbane City", "River bend towards Kangaroo Point", "free", "Big lawns for picnics, close to Translink", -27.4752, 153.0302),
    ("Captain Burke Park", "Kangaroo Point", "Under the Story Bridge", "free", "Story Bridge and Howard Smith Wharves fireworks up close", -27.4648, 153.0370),
    ("Eagle Street riverwalk", "Brisbane City", "Story Bridge views", "free", "Next to riverfront bars and restaurants", -27.4672, 153.0313),
    ("Howard Smith Wharves lawns", "Brisbane City", "Beside the Story Bridge", "check", "Walk-in lawn spaces at some venues. Book for guaranteed seats", -27.4615, 153.0358),
    ("Wilson Outlook Reserve", "Kangaroo Point", "Elevated, looking over the city", "free", "Smaller lookout that fills early", -27.4712, 153.0350),
    ("Victoria Park", "Herston", "City skyline from the north", "free", "Space to spread out, away from the river crowds", -27.4535, 153.0195),
    ("Highgate Hill Park", "Highgate Hill", "Panorama over West End and the CBD", "free", "Locals' favourite hilltop", -27.4893, 153.0128),
    ("Mt Coot-tha Lookout", "Mt Coot-tha", "Whole-city panorama", "free", "About 15 minutes from the city. Fireworks small but complete", -27.4847, 152.9586),
    ("Manly Harbour", "Manly (Bayside)", "Local harbour fireworks", "free", "Bayside's own early and midnight fireworks in past years", -27.4560, 153.1900),
    ("Redcliffe foreshore", "Redcliffe", "Moreton Bay", "check", "No public foreshore fireworks recently due to shorebird protections", -27.2290, 153.1110),
]
PILL = {
    "free": ("Free", "free"),
    "free-t": ("Free, ticketed", "free"),
    "paid": ("Paid ticket", "paid"),
    "check": ("Check entry", "check"),
}


def pill(t):
    label, cls = PILL[t]
    return f'<span class="pill pill--{cls}">{label}</span>'


# --------------------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------------------
def marquee():
    links = "".join(
        f'<a href="/?area={escape(a)}#directory">{escape(a)}</a>{icon("sparkle")}' for a in AREAS
    )
    dup = re.sub(r'<a ', '<a tabindex="-1" ', links)
    return f"""<nav class="marquee" aria-label="Browse events by area"><div class="mq-track">{links}</div><div class="mq-track" aria-hidden="true">{dup}</div></nav>"""


def priority_spotlight(prio):
    if not prio:
        return ""
    cells = ""
    for i, e in enumerate(prio[:3]):
        photo = next((CAT_PHOTO[c] for c in e["categories"] if c in CAT_PHOTO), "nye")
        price = "Free" if e["price_from"] == 0 else f"From {money(e['price_from'])}" if e["price_from"] else "See venue"
        inc = "".join(f"<li>{icon('check')}{escape(x)}</li>" for x in e["includes"][:3])
        loc = e["suburb"] if e["suburb"] in e["area"] else f'{e["suburb"]}, {e["area"]}'
        cells += f"""<article class="pr pr-{i} reveal" style="--i:{i}">
<div class="pr-media">{img(photo, "", sizes="(max-width: 900px) 100vw, 60vw")}</div>
<div class="pr-copy">
<span class="pr-kicker">{icon("star")} Priority listing</span>
<h3><a href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p class="pr-loc">{icon("map-pin")} {escape(loc)} · {icon("sparkle")} {escape(e['fireworks'])}</p>
<p class="pr-blurb">{escape(e['blurb'])}</p>
<ul class="pr-inc">{inc}</ul>
<div class="pr-foot"><span class="pr-price">{price}<small>{escape(e['price_text'])}</small></span>
<span class="pr-ctas"><a class="btn btn-gold btn-sm" href="{e['url']}" target="_blank" rel="noopener sponsored">Book {icon("arrow-up-right")}</a><a class="btn btn-ghost btn-sm" href="/events/{e['slug']}/">Details</a></span></div>
</div></article>"""
    return f"""<section class="sec sec--prio" aria-labelledby="prio-h"><div class="wrap">
<div class="sec-head split"><h2 id="prio-h" class="reveal">Priority listings</h2><p class="reveal" style="--i:1">Hand-picked NYE {Y} events with tickets on sale now. Venues can <a href="/list-your-event/">claim a priority spot</a>.</p></div>
<div class="prio">{cells}</div></div></section>"""


def featured_rail(featured):
    cards = "".join(
        f"""<a class="rc reveal" style="--i:{i};--gx:{(i * 37) % 100}%;--gy:{(i * 53) % 100}%" href="/events/{e['slug']}/">
<span class="rc-loc">{icon("map-pin")} {escape(e['suburb'])}</span>
<h3>{escape(e['name'])}</h3>
<p>{escape(e['blurb'])}</p>
<span class="rc-foot"><span class="rc-price">{money(e['price_from']) if e['price_from'] is not None else 'TBA'}</span><span class="rc-fw">{icon("sparkle")} {escape(e['fireworks'])}</span></span>
</a>""" for i, e in enumerate(featured)
    )
    return f"""<section class="sec sec--rail"><div class="wrap rail-head">
<h2 class="reveal">Featured this year</h2>
<div class="rail-btns"><button class="icon-btn" data-rail="-1" aria-label="Previous featured events">{icon("arrow-left")}</button><button class="icon-btn" data-rail="1" aria-label="Next featured events">{icon("arrow-right")}</button></div>
</div>
<div class="rail" data-rail-track tabindex="0" role="region" aria-label="Featured events">{cards}</div></section>"""


def bento():
    cells = [
        ("b-dinner", "bridge", "/new-years-eve-dinner-brisbane/", "Dinners with a view", "Riverside tables at South Bank, Howard Smith Wharves and Eagle Street.", "See dinners"),
        ("b-cruise", "blue", "/new-years-eve-cruises-brisbane/", "Out on the water", "Brisbane River cruises for the early show, midnight, or both.", "See cruises"),
        ("b-party", "red", "/new-years-eve-parties-brisbane/", "Parties and rooftops", "Howard Smith Wharves, Kangaroo Point and Valley rooftops.", "See parties"),
        ("b-family", None, "/family-new-years-eve-brisbane/", "Home by nine", "The free 7:45pm fireworks at South Bank, early sittings and family cruises.", "See family picks"),
    ]
    out = ""
    for i, (cls, photo, href, h, p, cta) in enumerate(cells):
        media = f'<div class="b-media">{img(photo, "", sizes="(max-width: 768px) 100vw, 50vw")}</div>' if photo else '<div class="b-glow" aria-hidden="true"></div>'
        out += f'<a class="b {cls} reveal" style="--i:{i}" href="{href}">{media}<div class="b-copy"><h3>{h}</h3><p>{p}</p><span class="b-go">{cta} {ARROW}</span></div></a>'
    return f"""<section class="sec"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">Pick your kind of night</h2><p class="reveal" style="--i:1">Four ways to see in {NY}, from a riverside table to a picnic rug at South Bank.</p></div>
<div class="bento">{out}</div></div></section>"""


def vantage_teaser():
    rows = "".join(
        f'<li><div><b>{escape(n)}</b><span>{escape(a)}</span></div>{pill(t)}</li>' for n, a, v, t, note, *_ in VANTAGE[:6]
    )
    return f"""<section class="sec"><div class="wrap zig">
<figure class="zig-media reveal">{img("blue", "", sizes="(max-width: 768px) 100vw, 50vw")}</figure>
<div class="zig-copy"><h2 class="reveal">Where to watch for free</h2>
<p class="reveal" style="--i:1">Crowds line the river from South Bank to Kangaroo Point. Here's where to set up, and which spots fill first.</p>
<ul class="vlist reveal" style="--i:2">{rows}</ul>
<a class="btn btn-ghost reveal" style="--i:3" href="/brisbane-fireworks-vantage-points/">Open the vantage map {ARROW}</a></div>
</div></section>"""


def quick_form(fid, heading, prices=False):
    """Short listing form: event URL, company, contact, email, phone. Sends by email or WhatsApp."""
    pkg = (f'<fieldset class="qf-pkg"><legend>Package</legend>'
           f'<label class="qf-opt"><input type="radio" name="package" value="Standard listing, ${P} + GST" checked>'
           f'<span><b>${P}</b><small>+ GST</small><em>Standard listing</em></span></label>'
           f'<label class="qf-opt qf-top6"><input type="radio" name="package" value="Top 6 featured, ${T6} + GST">'
           f'<span><b>${T6}</b><small>+ GST</small><em>Top 6 featured</em></span></label></fieldset>')
    sub = (f'No commission. Live within one business day.' if prices
           else f'From ${P} + GST. No commission. Live within one business day.')
    return f"""<form class="listing qf" id="{fid}" data-endpoint="{CONFIG['form_endpoint']}" data-payment="{CONFIG['payment_link']}" data-email="{CONFIG['contact_email']}">
<div class="qf-head"><p class="qf-title" id="{fid}-title">{heading}</p><p class="qf-sub">{sub}</p></div>
{pkg}
<div class="fld full"><label for="{fid}-url">Event URL *</label><input id="{fid}-url" name="event_url" type="url" required placeholder="https://"></div>
<div class="fld full"><label for="{fid}-co">Company name *</label><input id="{fid}-co" name="company" required autocomplete="organization"></div>
<div class="fld full"><label for="{fid}-contact">Contact name *</label><input id="{fid}-contact" name="contact_name" required autocomplete="name"></div>
<div class="fld"><label for="{fid}-email">Email *</label><input id="{fid}-email" name="email" type="email" required autocomplete="email"></div>
<div class="fld"><label for="{fid}-phone">Phone *</label><input id="{fid}-phone" name="phone" type="tel" required autocomplete="tel"></div>
<input type="hidden" name="_subject" value="New NYE in Brisbane listing request">
<input type="hidden" name="_template" value="table"><input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="fld full"><button class="btn btn-gold" type="submit">Send my listing request {ARROW}</button>
<p class="form-status" aria-live="polite"></p></div>
</form>"""


def page_home():
    prio = [e for e in EVENTS if e.get("priority")]
    featured = [e for e in EVENTS if e.get("featured") and not e.get("priority")]
    rest = [e for e in EVENTS if not e.get("featured") and not e.get("priority")]
    ordered = prio + featured + rest
    n = len(EVENTS)
    h1 = words("NYE in Brisbane", start=0) + " " + words(str(Y), accent={str(Y)}, start=3)
    body = f"""
{hero("nye", h1, f"NYE in Brisbane, sorted: {n} dinners, river cruises, parties and vantage points for Brisbane New Year's Eve. Compare and book direct.",
      f'<a class="btn btn-gold" href="#directory">Browse events {ARROW}</a><a class="btn btn-ghost" href="/brisbane-fireworks-vantage-points/">Vantage points</a></div>'
      f'<div><button type="button" class="list-pill" data-open-list>{icon("megaphone-simple")}<span>List your event <b>from ${P} + GST</b></span></button>',
      aside=countdown("lg") + deadline(), pos="50% 60%")}
<dialog class="list-modal" id="list-modal" aria-labelledby="hero-list-title">
<button type="button" class="list-close" data-close-list aria-label="Close">&times;</button>
{quick_form("hero-list", "List your NYE event")}
</dialog>
{marquee()}
{priority_spotlight(prio)}
{featured_rail(featured)}
{bento()}
{directory(ordered, f"Every Brisbane NYE {Y} event", "Filter by type, area or budget. Every listing shows the price, what's included and which fireworks you'll see.")}
{night_story("The night, hour by hour", "Scroll through 31 December. Timings follow recent years and are confirmed by Brisbane City Council closer to the night.")}
{vantage_teaser()}
{list_band()}
{faq_block(FAQ, "Questions, answered", "The things people ask most before the big night.")}
"""
    return layout(
        "/",
        f"NYE in Brisbane {Y}: New Year's Eve Fireworks, Events & Dinners",
        f"NYE in Brisbane {Y}: the live countdown, 7:45pm and midnight fireworks times, the best vantage points and {n}+ bookable New Year's Eve dinners, river cruises and parties.",
        body,
        head_extra=f'<link rel="preload" as="image" href="/img/{PHOTOS["nye"]["file"]}-1920.webp" imagesrcset="/img/{PHOTOS["nye"]["file"]}-960.webp 960w, /img/{PHOTOS["nye"]["file"]}-1920.webp {PHOTOS["nye"]["w"]}w" imagesizes="100vw">',
        schema=[item_list(ordered, f"Brisbane New Year's Eve {Y} events"), faq_schema(FAQ),
                {"@context": "https://schema.org", "@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/",
                 "logo": URL + "/favicon.svg", "email": CONFIG["contact_email"]}],
    )


CATEGORY_PAGES = [
    {
        "path": "/new-years-eve-dinner-brisbane/", "more": "Want to compare a dinner with a cruise or a party? Our {link} puts every option side by side.", "anchor": 1, "photo": "bridge", "pos": "50% 60%",
        "filter": lambda e: "dining" in e["categories"] or "fine-dining" in e["categories"],
        "title": f"New Year's Eve Dinner Brisbane {Y}: Restaurants with Fireworks Views",
        "h1": ("New Year's Eve dinners in Brisbane", None),
        "short": "Riverside tables, NYE set menus and early sittings with a view of the fireworks.",
        "desc": f"The best New Year's Eve dinners in Brisbane {Y}: riverside restaurants with fireworks views at South Bank, Howard Smith Wharves and Eagle Street, with prices and booking links.",
        "intro": "A riverfront table is the most comfortable way to watch the Brisbane fireworks: no hunting for grass, no crowds, and a long dinner while you wait for midnight. Early sittings usually catch the 7:45pm family fireworks and cost far less, while late sittings take you through to the midnight show.",
        "tips": ["Book early. Howard Smith Wharves and River Quay tables sell out well before December.", "Early sittings (about $99 to $215pp) are the best-value way to get a river view.", "Ask whether your table is guaranteed a fireworks view or only the venue is.", "Allow extra travel time, as road closures around South Brisbane start in the afternoon."],
    },
    {
        "path": "/new-years-eve-cruises-brisbane/", "more": "Not sold on the water? Browse {link}, from riverside dinners to free vantage points.", "anchor": 2, "photo": "blue", "pos": "50% 50%",
        "filter": lambda e: "cruise" in e["categories"],
        "title": f"New Year's Eve Cruise Brisbane {Y}: River Fireworks Cruises",
        "h1": ("Brisbane River New Year's Eve cruises", None),
        "short": "Early fireworks cruises, midnight dinner cruises and party boats on the Brisbane River.",
        "desc": f"Compare Brisbane River New Year's Eve cruises for {Y}: early fireworks cruises, midnight dinner cruises and party boats, with prices, departure points and inclusions.",
        "intro": "Being on the water puts you right in front of the fireworks launched along the river. Brisbane NYE cruises either catch the early show and return before 10pm, or head out in the evening and stay on the river for midnight. The river is closed to traffic around the launch sites during the displays, so return times depend on when it reopens.",
        "tips": ["Check whether the cruise covers the early show, midnight or both.", "Compare departure points: South Bank, New Farm, Hamilton and the City Botanic Gardens.", "Midnight cruises can return well after 12:30am, so plan your trip home.", "Most NYE cruises are 18+. MV Lady Brisbane is one of the few with child tickets."],
    },
    {
        "path": "/new-years-eve-parties-brisbane/", "more": "Looking for something calmer? The {link} also covers dinners, cruises and family picks.", "anchor": 3, "photo": "red", "pos": "50% 40%",
        "filter": lambda e: "party" in e["categories"] or "rooftop" in e["categories"],
        "title": f"Brisbane NYE Parties {Y}: Best New Year's Eve Parties & Rooftops",
        "h1": ("The best New Year's Eve parties in Brisbane", None),
        "short": "Howard Smith Wharves, Kangaroo Point, Eagle Street bars and Valley rooftops, with prices and tickets.",
        "desc": f"Brisbane's best New Year's Eve parties for {Y}: Howard Smith Wharves, Kangaroo Point, Eagle Street riverside bars and Fortitude Valley rooftops, with prices, inclusions and tickets.",
        "intro": "From Howard Smith Wharves under the Story Bridge to the Kangaroo Point riverfront and the rooftops of Fortitude Valley, these are the best NYE parties in Brisbane. Some sit right on the river with a full view of the fireworks. Others are rooftops, clubs and pubs where midnight is just part of the night.",
        "tips": ["Many parties release tickets in tiers, so the first release is the cheapest.", "Check whether drinks are included or pay-as-you-go.", "Most parties are 18+ with ID checks.", "Riverfront venues at Howard Smith Wharves, Eagle Street and Kangaroo Point have the best fireworks views."],
    },
    {
        "path": "/family-new-years-eve-brisbane/", "more": "For grown-up plans after the kids are asleep, see all the {link} in one place.", "anchor": 4, "photo": "nye", "pos": "50% 60%",
        "filter": lambda e: "family" in e["categories"] or "vantage" in e["categories"],
        "title": f"Family New Year's Eve Brisbane {Y}: Kid-Friendly NYE & Early Fireworks",
        "h1": ("Family-friendly New Year's Eve in Brisbane", None),
        "short": "The free 7:45pm fireworks at South Bank, early dinner sittings, family cruises and bridge climbs.",
        "desc": f"Kid-friendly ways to celebrate New Year's Eve {Y} in Brisbane: the free early fireworks at South Bank, family dinner sittings, family cruises and bridge climbs.",
        "intro": "Brisbane's 7:45pm fireworks are made for kids, so you can see a full river show and be home in bed long before midnight. South Bank is free and has plenty of food, while early dinner sittings and family cruises give you a seat, toilets and a guaranteed view.",
        "tips": ["Aim for the 7:45pm family fireworks with younger kids.", "South Bank is alcohol-free on the day, with bag checks and no scooters, bikes or pets.", "Pack hats, sunscreen, water, a picnic rug and ear protection for little ones.", "Agree on a meeting point in case anyone gets separated."],
    },
]


HOME_ANCHORS = ["NYE in Brisbane", "NYE in Brisbane guide", "every NYE in Brisbane event", "full NYE in Brisbane directory", "NYE in Brisbane events"]


def home_link(i):
    return f'<a href="/">{HOME_ANCHORS[i % len(HOME_ANCHORS)]}</a>'


def lede(intro, tips, side_title, more=""):
    t = "".join(f'<li class="reveal" style="--i:{i}">{icon("check")}<span>{x}</span></li>' for i, x in enumerate(tips))
    return f"""<section class="sec sec--tight"><div class="wrap lede">
<div><p class="lede-text reveal">{intro}</p>{f'<p class="lede-more reveal" style="--i:1">{more}</p>' if more else ''}</div>
<div class="lede-tips"><h2 class="reveal">{side_title}</h2><ul class="ticks">{t}</ul></div>
</div></section>"""


def page_category(c):
    events = [e for e in EVENTS if c["filter"](e)]
    events.sort(key=lambda e: (not e.get("priority"), not e.get("featured"), e["price_from"] if e["price_from"] is not None else 1e9))
    h1 = words(c["h1"][0]) + " " + words(str(Y), accent={str(Y)}, start=len(c["h1"][0].split()))
    body = f"""
{hero(c["photo"], h1, c["short"], f'<a class="btn btn-gold" href="#directory">Browse events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      aside=countdown("md") + deadline(), kind="page", pos=c["pos"], crumbs=crumb_html(("Home", "/"), (c["h1"][0], c["path"])))}
{lede(c["intro"], c["tips"], "Booking tips", c["more"].format(link=home_link(c["anchor"])))}
{directory(events, f"{len(events)} options, compared", "Prices are per person, from published packages. Confirm the current price with the venue.")}
{list_band()}"""
    return layout(
        c["path"], c["title"] + " | NYE in Brisbane", c["desc"], body,
        head_extra=f'<link rel="preload" as="image" href="/img/{PHOTOS[c["photo"]]["file"]}-1920.webp" imagesrcset="/img/{PHOTOS[c["photo"]]["file"]}-960.webp 960w, /img/{PHOTOS[c["photo"]]["file"]}-1920.webp {PHOTOS[c["photo"]]["w"]}w" imagesizes="100vw">',
        schema=[item_list(events, c["h1"][0]), breadcrumbs(("Home", "/"), (c["h1"][0], c["path"]))],
    )


def page_event(e):
    path = f"/events/{e['slug']}/"
    inc = "".join(f'<li class="reveal" style="--i:{i}">{icon("check")}<span>{escape(x)}</span></li>' for i, x in enumerate(e["includes"]))
    cats = ", ".join(CATEGORY_LABELS.get(c, c) for c in e["categories"])
    related = [x for x in EVENTS if x["slug"] != e["slug"] and (x["area"] == e["area"] or set(x["categories"]) & set(e["categories"]))][:3]
    photo = next((CAT_PHOTO[c] for c in e["categories"] if c in CAT_PHOTO), "nye")
    offer = {"@type": "Offer", "url": e["url"], "priceCurrency": "AUD", "availability": "https://schema.org/InStock",
             "validFrom": f"{Y}-01-01"}
    if e["price_from"] is not None:
        offer["price"] = e["price_from"]
    schema = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": f"{e['name']}: New Year's Eve {Y}",
        "description": e["blurb"] + " Includes: " + "; ".join(e["includes"]) + ".",
        "startDate": f"{Y}-12-31",
        "endDate": f"{NY}-01-01",
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "image": [f"{URL}/img/{PHOTOS[photo]['file']}-1920.webp", f"{URL}/og.jpg"],
        "location": {
            "@type": "Place", "name": e["venue"],
            "address": {"@type": "PostalAddress", "addressLocality": e["suburb"], "addressRegion": "QLD", "addressCountry": "AU"},
        },
        "organizer": {"@type": "Organization", "name": e["venue"].split(",")[0], "url": e["url"]},
        "offers": offer,
    }
    price_big = "Free" if e["price_from"] == 0 else money(e["price_from"]) if e["price_from"] else "TBA"
    body = f"""
{hero(photo, words(e['name']), escape(e['blurb']),
      f'<a class="btn btn-gold" href="{e["url"]}" target="_blank" rel="noopener sponsored">Book with the venue {icon("arrow-up-right")}</a><a class="btn btn-ghost" href="/#directory">All events</a>',
      kind="page", crumbs=crumb_html(("Home", "/"), ("Events", "/#directory"), (e["name"], path)))}
<section class="sec sec--tight"><div class="wrap event-layout">
<div class="event-main">
<h2 class="reveal">What's included</h2>
<ul class="ticks ticks--lg">{inc}</ul>
<div class="prose reveal">
<h2>About {escape(e['name'])}</h2>
<p>{escape(e['name'])} is at {escape(e['venue'])} in {escape(e['suburb'])} ({escape(e['area'])}). It's one of the {escape(cats.lower())} options for New Year's Eve {Y} in Brisbane. Fireworks: <b>{escape(e['fireworks'])}</b>. Age: <b>{escape(e['age'])}</b>.</p>
<p>Still deciding? Compare it with {home_link(EVENTS.index(e))} or browse <a href="/brisbane-fireworks-vantage-points/">vantage points along the river</a>. For the night itself, check the <a href="/plan-your-night/">fireworks timeline and transport tips</a>.</p>
<p class="notice">Details are based on the venue's published NYE information and can change. Prices marked TBC are from the most recent published year. Confirm the price, times and inclusions with {escape(e['venue'].split(',')[0])} before booking. Are you the venue? <a href="/list-your-event/">Claim and upgrade this listing</a>.</p>
</div></div>
<aside class="side reveal" style="--i:2">
<div class="side-price"><b>{price_big}</b><span>{escape(e['price_text'])}</span></div>
<dl><dt>Date</dt><dd>Thursday 31 December {Y}</dd><dt>Time</dt><dd>{escape(e['time'])}</dd>
<dt>Where</dt><dd>{escape(e['venue'])}</dd><dt>Fireworks</dt><dd>{escape(e['fireworks'])}</dd><dt>Age</dt><dd>{escape(e['age'])}</dd></dl>
<a class="btn btn-gold btn-block" href="{e['url']}" target="_blank" rel="noopener sponsored">Book with the venue {icon("arrow-up-right")}</a>
{countdown("sm")}
</aside>
</div></section>
<section class="sec"><div class="wrap"><div class="sec-head"><h2 class="reveal">You might also like</h2></div>
<div class="ev-grid">{''.join(card(x, i) for i, x in enumerate(related))}</div></div></section>
{list_band()}"""
    return layout(
        path,
        (f"{e['name']} {Y}" if "NYE" in e["name"] or "New Year" in e["name"] else f"{e['name']} NYE {Y}")
        + f", {e['suburb']} | NYE in Brisbane",
        f"{e['name']} New Year's Eve {Y} in {e['suburb']}, Brisbane: {e['price_text']}. {e['blurb']}"[:300],
        body, og_type="article", active="/#directory",
        schema=[schema, breadcrumbs(("Home", "/"), ("NYE events", "/#directory"), (e["name"], path))],
    )


def page_vantage():
    vp = [e for e in EVENTS if "vantage" in e["categories"]]
    faq = FAQ[1:3] + FAQ[5:6] + FAQ[7:8]
    points = [{"n": n, "a": a, "v": v, "t": PILL[t][0], "k": PILL[t][1], "note": note, "lat": lat, "lng": lng,
               **({"far": True} if lng > 153.1 else {})}
              for n, a, v, t, note, lat, lng in VANTAGE]
    rows = "".join(
        f'<li><button class="vp" data-vp="{i}"><span class="vp-top"><b>{escape(n)}</b>{pill(t)}</span><span class="vp-meta">{escape(a)}. {escape(v)}.</span><span class="vp-note">{escape(note)}</span></button></li>'
        for i, (n, a, v, t, note, *_) in enumerate(VANTAGE)
    )
    body = f"""
{hero("blue", words("Brisbane fireworks vantage points") + " " + words(str(Y), accent={str(Y)}, start=4),
      "South Bank, Kangaroo Point Cliffs, Story Bridge views and hilltop lookouts, mapped, with which spots fill first.",
      f'<a class="btn btn-gold" href="#map">Open the map {ARROW}</a><a class="btn btn-ghost" href="#ticketed">Bookable views</a>',
      aside=countdown("md") + deadline(), kind="page", pos="40% 60%",
      crumbs=crumb_html(("Home", "/"), ("Vantage points", "/brisbane-fireworks-vantage-points/")))}
<section class="sec" id="map"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">The river, mapped</h2><p class="reveal" style="--i:1">Pick a spot to fly to it. Capacity and entry rules are set each year by Brisbane City Council, South Bank Corporation and Queensland Police, and areas close once they're full. Victoria Bridge and the Kangaroo Point Green Bridge were not open for viewing in 2025.</p></div>
<div class="map-wrap reveal"><div id="vmap" class="vmap" role="region" aria-label="Map of Brisbane fireworks vantage points"></div>
<ol class="vps">{rows}</ol></div>
<script type="application/json" id="vp-data">{j(points)}</script>
</div></section>
{directory(vp, "Book a unique fireworks view", "Skip the picnic-rug scramble: watch from a kayak on the river or from the top of the Story Bridge.", show_filters=False, anchor="ticketed")}
<section class="sec sec--tight"><div class="wrap lede">
<div class="prose reveal">
<h2>How to choose a vantage point</h2>
<p><b>For the full official show</b>, head to South Bank: Clem Jones Promenade, Riverside Green, the Cultural Forecourt and River Quay put you right on the river.</p>
<p><b>For the classic skyline shot</b>, the Kangaroo Point Cliffs look straight across the river to the CBD, and Wilson Outlook Reserve gives you a little extra height.</p>
<p><b>To be close to the Story Bridge</b>, try Captain Burke Park, the Eagle Street riverwalk or the Howard Smith Wharves lawns. Fireworks launch from Howard Smith Wharves, right beside the bridge.</p>
<p><b>For space and a quieter night</b>, go up high: Mt Coot-tha Lookout, Highgate Hill Park or Victoria Park show the whole city, with the fireworks smaller but complete. On the bayside, Manly Harbour has run its own fireworks in past years.</p>
<p><b>With kids</b>, make the 7:45pm family fireworks your main event, and pick a spot close to food, toilets and a Translink stop.</p>
<p><b>Rather have a table or a deck?</b> Our <a href="/">NYE in Brisbane guide</a> lists every riverside dinner, cruise and party with a fireworks view.</p></div>
<div class="lede-tips"><h2 class="reveal">What to bring</h2><ul class="ticks">
<li>{icon("check")}<span>Picnic rug and low chair</span></li><li>{icon("check")}<span>Water in a sealed bottle, snacks, hats and sunscreen. Brisbane NYE is often over 30°C</span></li>
<li>{icon("check")}<span>Charged phone and a power bank</span></li><li>{icon("check")}<span>Insect repellent and a light rain jacket for summer storms</span></li><li>{icon("check")}<span>No glass or alcohol at South Bank. Check the banned-items list before you go</span></li></ul></div>
</div></section>
{faq_block(faq, "Vantage point questions", "Free or ticketed, early or late: what to know before you pick a spot.")}
{list_band()}"""
    head = ('<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">'
            '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin="" defer></script>')
    return layout(
        "/brisbane-fireworks-vantage-points/",
        f"Brisbane NYE Fireworks Vantage Points {Y}: Best Free Spots & Map | NYE in Brisbane",
        f"The best places to watch the Brisbane New Year's Eve fireworks in {Y}: a map of South Bank, Kangaroo Point Cliffs, the City Botanic Gardens, Story Bridge views and Mt Coot-tha, plus when to arrive.",
        body, head_extra=head, schema=[faq_schema(faq), item_list(vp, "Bookable fireworks experiences"),
                                       breadcrumbs(("Home", "/"), ("Vantage points", "/brisbane-fireworks-vantage-points/"))],
    )


def page_plan():
    faq = [FAQ[0], FAQ[6], FAQ[7], FAQ[8]]
    body = f"""
{hero("bridge", words("Plan your Brisbane NYE") + " " + words(str(Y), accent={str(Y)}, start=4),
      "Fireworks times, the night's run sheet, free Translink travel, road closures and what to bring.",
      f'<a class="btn btn-gold" href="#night">See the timeline {ARROW}</a><a class="btn btn-ghost" href="#transport">Transport</a>',
      aside=countdown("md") + deadline(), kind="page", crumbs=crumb_html(("Home", "/"), ("Plan your night", "/plan-your-night/")))}
{night_story("Fireworks times and the night's schedule", f"Based on recent years. Brisbane City Council publishes the final {Y} program closer to New Year's Eve.")}
<section class="sec sec--tight" id="transport"><div class="wrap prose prose--wide reveal">
<p>Once you know how you're getting there, pick where you're going from <a href="/">every NYE in Brisbane event</a> in our directory.</p>
<h2>Getting there by public transport</h2>
<p>Public transport is the easiest way to get to and from the river on New Year's Eve. In 2024 and 2025 all Translink buses, trains, ferries and trams were free from 8pm on 31 December until 5:30am on 1 January, with extra trains running between the two fireworks shows and after midnight. South Brisbane, South Bank and Central stations get extremely busy.</p>
<ul><li>Plan your trip on <a href="https://translink.com.au" rel="noopener" target="_blank">translink.com.au</a> and check the special New Year's Eve service changes.</li>
<li>CityCat and cross-river ferries pause while the fireworks are on, and some terminals close for the evening (QUT Gardens Point closed from 4pm in 2024).</li>
<li>Have a back-up stop in mind. Walking 10 to 15 minutes to a quieter station or bus stop often saves an hour.</li>
<li>After midnight, expect queues. Stay for a drink or snack and leave once the first wave has gone.</li></ul>
<h2 id="roads">Road closures and driving</h2>
<p>In 2025, streets around South Brisbane and Kangaroo Point, including parts of Grey, Melbourne, Stanley and Ernest streets, closed from 4pm on 31 December until about 2am. CBD streets near the river, including parts of North Quay, Adelaide, George, Elizabeth and William streets, closed from 5pm, and Gardens Point Road was under traffic control from 7:30pm. Victoria Bridge closes to pedestrians during the displays. The South Bank car park needed a pre-booked reservation in 2025. If you have to drive, park well outside the closure zone and finish the trip by public transport.</p>
<h2 id="boating">Boating on the river</h2>
<p>The Brisbane River is closed to boats around the launch sites during the fireworks, and private vessels must follow Maritime Safety Queensland and police directions. For most people a licensed <a href="/new-years-eve-cruises-brisbane/">NYE cruise</a> or a guided kayak tour is the easiest way to see the show from the water.</p>
<h2 id="accessibility">Accessibility</h2>
<p>South Bank Parklands is largely flat with step-free paths along the riverfront, but it gets very crowded. Arrive early, plan your exit and check the official event page for accessibility information. Many of the riverside venues in our directory have step-free access. Contact the venue to confirm.</p>
<h2>Safety and wellbeing</h2>
<ul><li>Drink plenty of water. Brisbane NYE is usually hot and humid, with a chance of evening storms.</li><li>Agree on a meeting point with your group.</li><li>Follow police and staff directions. Areas close when full.</li><li>Look after your mates, and get help from first-aid stations if you need it.</li></ul>
</div></section>
{faq_block(faq, "Planning questions", "Times, transport and the rules on the night.")}
{list_band()}"""
    return layout(
        "/plan-your-night/",
        f"Brisbane NYE {Y} Fireworks Times, Transport & Planning Guide | NYE in Brisbane",
        f"Brisbane New Year's Eve {Y} planning guide: 7:45pm and midnight fireworks times, the schedule for the night, free Translink travel, road closures, accessibility and what to bring.",
        body, schema=[faq_schema(faq), breadcrumbs(("Home", "/"), ("Plan your night", "/plan-your-night/"))],
    )


def season_section():
    # Bars show the typical shape of the season (relative interest), not measured search volumes.
    months = [
        ("October", "Building", "Planning begins", "Riverside parties, cruises and restaurants release tickets, and Brisbane starts searching \"NYE in Brisbane\". Groups start comparing options.", "List now and you're live for the whole season."),
        ("November", "Rising", "Comparing and booking", "Searchers compare prices, inclusions and fireworks views side by side. Riverfront tables, cruises and party tickets get booked.", "Your price, inclusions and Book button win the comparison."),
        ("December", "Peak", "Peak searches, last-minute rush", "Search interest hits its peak. People chase the last tables, final release tiers and late tickets right up to 31 December.", "Sell your remaining tickets while demand is at its highest."),
    ]
    cols = "".join(
        f"""<div class="mo mo-{i} reveal" style="--i:{i}"><div class="mo-bar" aria-hidden="true"><span></span></div>
<p class="mo-num"><b>{n}</b> relative interest</p><h3><span>{m}</span>{t}</h3><p>{d}</p><p class="mo-win">{icon("arrow-right")} {w}</p></div>""" for i, (m, n, t, d, w) in enumerate(months)
    )
    return f"""<section class="sec" id="season"><div class="wrap">
<div class="sec-head split"><h2 class="reveal">Brisbane books New Year's Eve in three months</h2>
<p class="reveal" style="--i:1">Every year, searches like "New Year's Eve Brisbane", "NYE Brisbane" and "New Year's Eve dinner Brisbane" climb from October and peak in the final weeks of December, mostly on a phone. That's when people choose and buy.</p></div>
<div class="months">{cols}</div>
<p class="fineprint reveal">The bars show the typical seasonal pattern of search interest from October to December, as relative interest, not exact volumes.</p>
</div></section>"""


def page_list():
    has_pay = "YOUR_" not in CONFIG["payment_link"]
    form_sub = (f"Fill this in, then pay ${P} + GST securely. We'll publish your page and email you the link." if has_pay
                else f"Fill this in and we'll email you a ${P} + GST invoice (or ${T6} + GST for Top 6) within one business day. Your page goes live once it's paid.")
    submit_label = f"Continue to payment, ${P} + GST" if has_pay else "Send my listing request"
    cats = "".join(f'<option value="{k}">{v}</option>' for k, v in CATEGORY_LABELS.items() if k not in ("budget", "free"))
    faq = [
        ("What do I get for $" + str(P) + " + GST?", "A dedicated event page built for search, with Google Event structured data. You also get a listing in our main directory and the matching category pages (dinners, cruises, parties, family), a direct link to your own booking page, and edits until 31 December."),
        ("What is the Top 6 package?", "For $" + T6 + " + GST your event takes one of only six featured spots at the top of the home page and the directory, with a Featured badge, top placement on its category pages and everything in the standard listing. Spots are first come, first served."),
        ("Why should I list now rather than in December?", "Search interest in Brisbane New Year's Eve builds from October and peaks in the final weeks of December. Listing early means your page is live and indexed by Google for the whole season, not just the last-minute rush. New pages can take days or weeks to rank, so the earlier you're in, the more of the season you capture. It's the same $" + str(P) + " + GST whenever you list."),
        ("Do you take commission on bookings?", "No. Guests book directly with you through your own link, and you keep 100% of every ticket."),
        ("How long does my listing stay live?", f"Your listing stays live until New Year's Day {NY}, then rolls into our archive. Previous listers get first right to renew for next year."),
        ("How fast will my listing go live?", "Usually within one business day of payment. We'll email you the link."),
        ("Can I update prices or details?", "Yes. Email us any changes (sold-out tiers, price releases, new acts) and we'll update your page."),
    ]
    why = [
        ("target", "High-intent visitors", "People only visit a NYE guide when they're about to book."),
        ("magnifying-glass", "Our name is the search", '<a href="/">NYE in Brisbane</a> is built around the exact phrases people type into Google.'),
        ("file-text", "Your own SEO page", "A dedicated page with Google Event schema, eligible for event rich results."),
        ("squares-four", "Listed where people browse", "The main directory plus every matching category page."),
        ("hand-coins", "Zero commission", "Guests click straight through to your booking page."),
        ("pencil-simple", "Updates until NYE", "Change prices, add tiers or mark sold-out tiers any time."),
    ]
    why_html = "".join(
        f'<li class="reveal" style="--i:{i}">{icon(ic)}<div><b>{t}</b><span>{d}</span></div></li>' for i, (ic, t, d) in enumerate(why)
    )
    h1 = words("List your New Year's Eve event")
    body = f"""
{hero("nye", h1, "October to December is when Brisbane searches for its New Year's Eve plans. Be the event they find.",
      f'<a class="btn btn-gold" href="#form">List your event {ARROW}</a><a class="btn btn-ghost" href="#season">See the season</a></div><div class="hero-cd">' + countdown("md", "left to sell this season") + deadline(),
      aside=quick_form("form", "Choose your package", prices=True), kind="page hero--form", pos="50% 60%",
      crumbs=crumb_html(("Home", "/"), ("List your event", "/list-your-event/")))}
{season_section()}
<section class="sec"><div class="wrap offer">
<div class="offer-why"><h2 class="reveal">Why venues list here</h2><ul class="why">{why_html}</ul>
<p class="payoff reveal">At typical riverside NYE prices of $150 to $350 a head, a few bookings cover your ${P} + GST listing. Everything after that is yours.</p></div>
<div class="tickets">
<div class="ticket reveal" style="--i:2">
<div class="ticket-main">
<p class="ticket-kicker">Admit one listing, NYE {Y}</p>
<div class="ticket-amt"><sup>$</sup>{P}</div>
<p class="ticket-sub">AUD + GST. One-off. No commission.</p>
<ul class="ticks">
<li>{icon("check")}<span>Dedicated event page with Google Event schema</span></li>
<li>{icon("check")}<span>Directory and category page placement</span></li>
<li>{icon("check")}<span>Book button straight to your site</span></li>
<li>{icon("check")}<span>Unlimited edits until 31 December</span></li>
<li>{icon("check")}<span>Live within one business day</span></li>
</ul></div>
<div class="ticket-stub"><span>Valid Oct to Dec {Y}</span><a class="btn btn-gold btn-block" href="#form">List your event {ARROW}</a></div>
</div>
<div class="ticket ticket-top6 reveal" style="--i:3">
<div class="ticket-main">
<p class="ticket-kicker">Top 6 featured, only 6 spots</p>
<div class="ticket-amt"><sup>$</sup>{T6}</div>
<p class="ticket-sub">AUD + GST. One-off. No commission.</p>
<ul class="ticks">
<li>{icon("check")}<span>One of 6 featured spots at the top of the home page</span></li>
<li>{icon("check")}<span>Top of the directory and your category pages</span></li>
<li>{icon("check")}<span>Featured badge on your listing</span></li>
<li>{icon("check")}<span>Everything in the standard listing</span></li>
</ul></div>
<div class="ticket-stub"><span>First come, first served</span><a class="btn btn-gold btn-block" href="#form">Get a Top 6 spot {ARROW}</a></div>
</div>
</div>
</div></section>
{faq_block(faq, "Listing questions", "Everything venues ask before they list.")}"""
    service = {
        "@context": "https://schema.org", "@type": "Service", "name": f"NYE {Y} event listing",
        "provider": {"@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/"},
        "areaServed": "Brisbane, QLD",
        "offers": [{"@type": "Offer", "name": "Standard listing", "price": P, "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": P, "priceCurrency": "AUD", "valueAddedTaxIncluded": False}},
                   {"@type": "Offer", "name": "Top 6 featured", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "valueAddedTaxIncluded": False}}],
    }
    return layout(
        "/list-your-event/",
        f"List Your New Year's Eve Event in Brisbane, ${P} + GST | NYE in Brisbane",
        f"Promote your Brisbane New Year's Eve {Y} party, dinner or cruise. ${P} + GST flat fee or ${T6} + GST for a Top 6 spot, no commission: a dedicated SEO event page, directory placement and a direct booking link.",
        body, schema=[service, faq_schema(faq), breadcrumbs(("Home", "/"), ("List your event", "/list-your-event/"))],
    )


def page_about():
    body = f"""
{hero("bridge", words("About NYE in Brisbane"), "An independent guide to the river city's biggest night, built for people planning it.",
      f'<a class="btn btn-gold" href="/">Browse events {ARROW}</a><a class="btn btn-ghost" href="/list-your-event/">List your event</a>',
      kind="page", crumbs=crumb_html(("Home", "/"), ("About", "/about/")))}
<section class="sec sec--tight"><div class="wrap lede">
<div class="prose reveal">
<h2>What we do</h2>
<p>NYE in Brisbane brings every way to see in the new year on the Brisbane River into one place. That means riverside dinners, fireworks cruises, rooftop parties, family picks and the best free vantage points, each with its price, what's included and which fireworks you'll see.</p>
<p>Start with the <a href="/">NYE in Brisbane</a> directory, then filter by area, budget or type. Every listing links straight to the venue to book. We don't take commission, so the price you see is the venue's price.</p>
<h2>Independent, not official</h2>
<p>We're an independent guide. The Lord Mayor's New Year's Eve Fireworks are run by Brisbane City Council, which publishes the final program closer to the night. We follow its announcements and update our <a href="/plan-your-night/">planning guide</a> and <a href="/brisbane-fireworks-vantage-points/">vantage points map</a> as details are confirmed.</p>
<h2>For venues</h2>
<p>If you run a New Year's Eve event in Brisbane, you can <a href="/list-your-event/">list it for ${P} + GST</a>. You get your own event page, a place in the directory and a direct booking link, with no commission.</p>
</div>
<div class="lede-tips"><h2 class="reveal">Get in touch</h2><ul class="ticks">
<li>{icon("envelope-simple")}<span><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></span></li>
<li>{icon("whatsapp-logo")}<span><a href="https://wa.me/61488898835" target="_blank" rel="noopener">WhatsApp +61 488 898 835</a></span></li>
<li>{icon("clock")}<span>We reply within one business day</span></li></ul></div>
</div></section>
{list_band()}"""
    return layout(
        "/about/",
        f"About NYE in Brisbane: Independent Brisbane New Year's Eve Guide",
        f"About NYE in Brisbane, the independent guide to Brisbane New Year's Eve {Y}: how we list dinners, cruises, parties and vantage points, and how venues can list their event.",
        body, schema=[breadcrumbs(("Home", "/"), ("About", "/about/")),
                      {"@context": "https://schema.org", "@type": "AboutPage", "name": "About NYE in Brisbane", "url": URL + "/about/"}],
    )


def page_404():
    body = hero("red", words("This page fizzled out"), "The page you're after isn't here, but the fireworks still are.",
                f'<a class="btn btn-gold" href="/">Back to all events {ARROW}</a>', aside=countdown("md") + deadline(), kind="page")
    return layout("/404.html", "Page not found | NYE in Brisbane", "Page not found.", body).replace(
        'content="index,follow', 'content="noindex,follow')


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0b0e15"/><g stroke="#e3ac4c" stroke-linecap="round" stroke-width="3.5"><path d="M32 30V10"/><path d="M33.5 30.5 47 17"/><path d="M34 32h20"/><path d="M33.5 33.5 47 47"/><path d="M32 34v20"/><path d="M30.5 33.5 17 47"/><path d="M30 32H10"/><path d="M30.5 30.5 17 17"/></g><circle cx="32" cy="32" r="3.5" fill="#f2ead9"/></svg>"""

OG_HTML = f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700..800&family=Geist:wght@500&display=swap" rel="stylesheet">
<style>body{{margin:0;width:1200px;height:630px;background:#080a10;color:#f2ead9;font-family:Geist,sans-serif;position:relative;overflow:hidden}}
img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:70% 60%}}
.s{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,10,16,.94) 0%,rgba(8,10,16,.75) 45%,rgba(8,10,16,.1) 100%)}}
.t{{position:absolute;left:72px;top:96px;width:640px}}h1{{font-family:'Bricolage Grotesque',sans-serif;font-size:92px;line-height:.95;letter-spacing:-.03em;margin:0}}
h1 span{{color:#e3ac4c}}p{{font-size:30px;color:#cfc6b4;margin:28px 0 0;line-height:1.35}}
.b{{position:absolute;left:72px;bottom:72px;font-size:24px;color:#e3ac4c;letter-spacing:.02em}}</style></head><body>
<img src="/img/{PHOTOS['nye']['file']}-1920.webp" alt=""><div class="s"></div>
<div class="t"><h1>Brisbane New Year's Eve <span>{Y}</span></h1><p>Dinners, river cruises, parties and vantage points for the river city's biggest night.</p></div>
<div class="b">nyeinbrisbane.com</div>
</body></html>"""


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    pages = {"/": page_home(), "/brisbane-fireworks-vantage-points/": page_vantage(),
             "/plan-your-night/": page_plan(), "/list-your-event/": page_list(), "/about/": page_about()}
    for c in CATEGORY_PAGES:
        pages[c["path"]] = page_category(c)
    for e in EVENTS:
        pages[f"/events/{e['slug']}/"] = page_event(e)
    for path, html in pages.items():
        f = OUT / path.strip("/") / "index.html" if path != "/" else OUT / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(html)
    (OUT / "404.html").write_text(page_404())
    shutil.copy(ROOT / "src" / "style.css", OUT / "style.css")
    shutil.copy(ROOT / "src" / "main.js", OUT / "main.js")
    (OUT / "keep").mkdir(exist_ok=True)
    shutil.copy(ROOT / "src" / "keep.html", OUT / "keep" / "index.html")
    shutil.copytree(ROOT / "src" / "img", OUT / "img")
    (OUT / "favicon.svg").write_text(FAVICON)
    (OUT / "og.html").write_text(OG_HTML)
    if (ROOT / "src" / "og.jpg").exists():
        shutil.copy(ROOT / "src" / "og.jpg", OUT / "og.jpg")
    (OUT / ".nojekyll").write_text("")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /og.html\n\nSitemap: {URL}/sitemap.xml\n")
    prio = lambda p: "1.0" if p == "/" else "0.6" if p.startswith("/events/") else "0.8"
    sm = "".join(
        f"<url><loc>{URL}{p}</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>{prio(p)}</priority></url>\n"
        for p in pages
    )
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm}</urlset>\n')
    print(f"Built {len(pages)} pages into {OUT}")


if __name__ == "__main__":
    build()
