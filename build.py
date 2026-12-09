#!/usr/bin/env python3
"""Static site generator for NYE in Brisbane.

Edit data/events.json (and the CONFIG block below), then run:
    python3 build.py
The complete site is written to ./docs, which Vercel serves as-is (see vercel.json).
"""
import json
import shutil
from datetime import date
from html import escape
from pathlib import Path

# --------------------------------------------------------------------------------------
# CONFIG: change these before going live
# --------------------------------------------------------------------------------------
CONFIG = {
    "site_name": "NYE in Brisbane",
    "site_url": "https://nyeinbrisbane.com", # your live domain, no trailing slash
    "contact_email": "aj@metatapdigital.com",
    "listing_price": 450,                              # AUD, + GST
    "top6_price": 1950,                              # AUD, + GST, Top 6 featured placement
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
    ("/", "Home"),
    ("/#directory", "All events"),
    ("/new-years-eve-dinner-brisbane/", "Dinners"),
    ("/new-years-eve-cruises-brisbane/", "Cruises"),
    ("/new-years-eve-parties-brisbane/", "Parties"),
    ("/brisbane-fireworks-vantage-points/", "Vantage points"),
    ("/plan-your-night/", "Plan"),
]


def j(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")


def money(n):
    return "Free" if n == 0 else f"${n:,.0f}"


SKYLINE = """<svg class="skyline" viewBox="0 0 1440 230" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c0a26"/><stop offset="1" stop-color="#07061a"/></linearGradient>
<linearGradient id="wt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1450" stop-opacity=".9"/><stop offset="1" stop-color="#07061a"/></linearGradient></defs>
<g fill="url(#sk)">
<rect x="0" y="120" width="40" height="80"/><rect x="44" y="96" width="34" height="104"/><rect x="82" y="130" width="28" height="70"/>
<rect x="114" y="70" width="40" height="130"/><rect x="158" y="108" width="30" height="92"/><rect x="192" y="86" width="26" height="114"/>
<rect x="222" y="124" width="36" height="76"/><rect x="262" y="58" width="30" height="142"/><rect x="296" y="96" width="38" height="104"/>
<rect x="338" y="40" width="34" height="160"/><rect x="350" y="26" width="10" height="16"/><rect x="376" y="80" width="30" height="120"/>
<rect x="410" y="112" width="40" height="88"/><rect x="454" y="66" width="28" height="134"/><rect x="486" y="100" width="36" height="100"/>
<rect x="560" y="60" width="36" height="140"/><rect x="600" y="22" width="32" height="178"/><rect x="636" y="90" width="40" height="110"/>
<rect x="680" y="54" width="30" height="146"/><rect x="714" y="100" width="44" height="100"/><rect x="762" y="120" width="34" height="80"/>
<rect x="1290" y="110" width="38" height="90"/><rect x="1332" y="84" width="30" height="116"/><rect x="1366" y="126" width="40" height="74"/><rect x="1410" y="100" width="30" height="100"/>
<rect x="912" y="88" width="14" height="112"/><rect x="1126" y="88" width="14" height="112"/>
</g>
<g fill="none" stroke="#0c0a26" stroke-width="6" stroke-linejoin="round"><path d="M826 150 L919 96 L1026 138 L1133 96 L1226 150"/><path d="M826 150 L1226 150" stroke-width="6"/></g>
<g stroke="#0c0a26" stroke-width="2">""" + "".join(
    f'<line x1="{x}" y1="150" x2="{x}" y2="{(150 - (x - 826) * 54 / 93) if x <= 919 else (96 + (x - 919) * 42 / 107) if x <= 1026 else (138 - (x - 1026) * 42 / 107) if x <= 1133 else (96 + (x - 1133) * 54 / 93):.0f}"/>'
    for x in range(846, 1226, 20)
) + """</g>
<rect x="0" y="198" width="1440" height="32" fill="url(#wt)"/>
</svg>"""


def countdown(mini=False):
    units = [("d", "Days"), ("h", "Hours"), ("m", "Minutes"), ("s", "Seconds")]
    inner = "".join(
        f'<div class="cd-unit"><div class="cd-num" data-u="{k}">--</div><div class="cd-label">{v}</div></div>'
        for k, v in units
    )
    return f'<div class="countdown{" mini" if mini else ""}" data-countdown role="timer" aria-label="Countdown to midnight, New Year\'s Eve {Y} in Brisbane">{inner}</div>'


def layout(path, title, description, body, schema=None, og_type="website", active=None):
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
    nav = "".join(
        f'<li><a href="{h}"{cur if h == (active or path) else ""}>{t}</a></li>' for h, t in NAV
    )
    ld = "".join(f'<script type="application/ld+json">{j(s)}</script>' for s in schemas)
    return f"""<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="geo.region" content="AU-QLD"><meta name="geo.placename" content="Brisbane">
<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{CONFIG['site_name']}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{URL}/og.png"><meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{URL}/og.png">
<meta name="theme-color" content="#07061a">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700;800&family=Playfair+Display:wght@700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">
{ld}
<script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script><script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="wrap">
<a class="logo" href="/">NYE <span>in Brisbane</span></a>
<nav aria-label="Main"><ul>{nav}</ul></nav>
<a class="btn btn-primary btn-sm" href="/list-your-event/">List your event</a>
<button class="menu-btn" aria-label="Menu" aria-expanded="false">☰</button>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
<div class="fgrid">
<div><a class="logo" href="/">NYE <span>in Brisbane</span></a>
<p class="muted">The independent guide to New Year's Eve {Y} in Brisbane: fireworks vantage points, river cruises, dinners and parties, all in one place.</p>
{countdown(mini=True)}</div>
<div><h4>Explore</h4><ul>
<li><a href="/#directory">All NYE events</a></li><li><a href="/new-years-eve-dinner-brisbane/">NYE dinners</a></li>
<li><a href="/new-years-eve-cruises-brisbane/">NYE cruises</a></li><li><a href="/new-years-eve-parties-brisbane/">NYE parties</a></li>
<li><a href="/family-new-years-eve-brisbane/">Family NYE</a></li></ul></div>
<div><h4>Plan</h4><ul>
<li><a href="/brisbane-fireworks-vantage-points/">Vantage points</a></li><li><a href="/plan-your-night/">Fireworks times</a></li>
<li><a href="/plan-your-night/#transport">Transport</a></li><li><a href="/#faq">FAQ</a></li></ul></div>
<div><h4>Venues</h4><ul>
<li><a href="/list-your-event/">List your event: ${P} + GST</a></li>
<li><a href="mailto:{CONFIG['contact_email']}">{CONFIG['contact_email']}</a></li></ul></div>
</div>
<p class="fine">NYE in Brisbane is an independent guide and is not affiliated with Brisbane City Council, South Bank Corporation or the Lord Mayor's New Year's Eve Fireworks. Prices and details are supplied by venues or based on published information and may change. Where a 2026 price isn't published yet, we show the most recent price and mark it TBC. Always confirm with the venue before booking. We acknowledge the Turrbal and Jagera peoples, the Traditional Custodians of the land and waters of Meanjin (Brisbane). © {Y} {CONFIG['site_name']}.</p>
</div></footer>
<script src="/main.js" defer></script>
</body>
</html>"""


# --------------------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------------------
def card(e, i):
    cats = " ".join(e["categories"])
    search = " ".join([e["name"], e["venue"], e["suburb"], e["area"], " ".join(e["categories"]), e["blurb"]]).lower()
    tags = "".join(f'<span class="tag">{CATEGORY_LABELS.get(c, c)}</span>' for c in e["categories"][:3])
    price = e["price_from"]
    price_html = (
        "Free<small>check entry rules</small>" if price == 0
        else f"{money(price)}<small>from, per person</small>" if price
        else "TBA<small>see venue</small>"
    )
    return f"""<article class="card{' featured' if e.get('featured') else ''}" data-cats="{cats}" data-area="{escape(e['area'])}" data-price="{price if price is not None else ''}" data-featured="{1 if e.get('featured') else 0}" data-order="{i}" data-search="{escape(search)}">
{'<span class="badge">Featured</span>' if e.get('featured') else ''}
<div class="loc">📍 {escape(e['suburb'] if e['suburb'] in e['area'] else e['suburb'] + ' · ' + e['area'])}</div>
<h3><a href="/events/{e['slug']}/">{escape(e['name'])}</a></h3>
<p>{escape(e['blurb'])}</p>
<div class="tags"><span class="tag fw">🎆 {escape(e['fireworks'])}</span>{tags}</div>
<div class="meta"><div class="price">{price_html}</div>
<div class="actions"><a class="btn btn-ghost btn-sm" href="/events/{e['slug']}/">Details</a><a class="btn btn-primary btn-sm" href="{e['url']}" target="_blank" rel="noopener sponsored">Book</a></div></div>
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
    filters = f"""<div class="filters" role="group" aria-label="Filter by type">{chips}</div>
<div class="toolbar"><input id="q" type="search" placeholder="Search venue, suburb, vibe…" aria-label="Search events">
<select id="area" aria-label="Filter by area">{areas}</select>
<select id="sort" aria-label="Sort"><option value="featured">Sort: Featured</option><option value="low">Price: low to high</option><option value="high">Price: high to low</option></select></div>
<p class="count" aria-live="polite"></p>""" if show_filters else ""
    cards = "".join(card(e, i) for i, e in enumerate(events))
    return f"""<section id="{anchor}" data-directory><div class="wrap">
<div class="section-head"><h2>{heading}</h2><p>{sub}</p></div>
{filters}
<div class="grid">{cards}</div>
<p class="empty">No events match that search. Try another filter, or <a href="/list-your-event/">list yours</a>.</p>
</div></section>"""


def season_section(p):
    months = [
        ("October", "Planning begins",
         "Riverside parties, cruises and restaurants release tickets, and Brisbane starts searching \"NYE Brisbane\". Early birds lock in their plans and groups start comparing options.",
         "List now and you're live for the whole season, from day one."),
        ("November", "Comparing &amp; booking",
         "Searchers compare prices, inclusions and fireworks views side by side. This is when riverfront tables, cruises and party tickets get booked.",
         "Your page, with its price, inclusions and a Book button, wins the comparison."),
        ("December", "Peak searches &amp; last-minute rush",
         "Search interest hits its peak. People chase the last tables, final release tiers and late tickets right up to 31 December.",
         "Sell your remaining tickets and late seatings while demand is at its highest."),
    ]
    cards = "".join(
        f'''<div class="card season-card"><span class="season-step">{i + 1}</span><div class="loc">{m}</div><h3>{t}</h3><p>{d}</p>
<p class="season-win">✦ {w}</p></div>''' for i, (m, t, d, w) in enumerate(months)
    )
    return f"""<section id="season"><div class="wrap">
<div class="section-head"><span class="eyebrow">The NYE search season</span>
<h2>Brisbane books New Year's Eve in <span class="grad">three months</span></h2>
<p>Every year, searches like "New Year's Eve Brisbane", "NYE Brisbane" and "New Year's Eve dinner Brisbane" climb from October and peak in the final weeks of December. That's when people choose a venue and buy tickets. If your event isn't in front of them then, they book somewhere else.</p></div>
<div class="season-bar" aria-hidden="true"><span style="--h:34%">Oct</span><span style="--h:62%">Nov</span><span style="--h:100%">Dec</span></div>
<p class="muted" style="text-align:center;font-size:.8rem;margin:-6px 0 30px">Shows the typical seasonal pattern of search interest, not exact volumes.</p>
<div class="grid">{cards}</div>
<div class="band" style="margin-top:40px">
<div><h2>One listing. The whole season.</h2><p>At typical riverside NYE prices of $150–$350 a head, a few bookings cover your ${p} + GST listing. Everything after that is profit, with zero commission.</p></div>
<a class="btn" href="#form">Claim your spot →</a></div>
</div></section>"""


def list_band():
    return f"""<section><div class="wrap"><div class="band">
<div><h2>Selling NYE tickets in Brisbane?</h2><p>October to December is when Brisbane searches for its New Year's Eve plans. Get your event in front of them for a flat ${P} + GST, with no commission.</p></div>
<a class="btn" href="/list-your-event/">List your event →</a></div></div></section>"""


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


# --------------------------------------------------------------------------------------
# Content: FAQ, timeline, vantage points
# --------------------------------------------------------------------------------------
FAQ = [
    (f"What time are the Brisbane New Year's Eve fireworks in {Y}?",
     f"Brisbane has two main fireworks shows over the Brisbane River on Thursday 31 December {Y}: an early show for families and the midnight show to welcome {NY}. In 2024 and 2025 the early fireworks were at 7:45pm, and in 2025 Brisbane City Council added drone shows at 9pm and 11pm and launched fireworks from four river precincts: South Bank, Queen's Wharf, Howard Smith Wharves and the Riverside Centre. Council confirms the {Y} times closer to the night, so check before you go."),
    ("Where is the best place to watch the Brisbane fireworks?",
     "South Bank Parklands is the official hub. Clem Jones Promenade, Riverside Green, the Cultural Forecourt and River Quay are the recommended spots. Other popular free vantage points are the Kangaroo Point Cliffs, the City Botanic Gardens, Captain Burke Park under the Story Bridge, the Eagle Street riverwalk, Wilson Outlook Reserve and, for a full skyline panorama, the Mt Coot-tha Lookout. For a guaranteed spot, book a riverfront dinner, party or <a href=\"/new-years-eve-cruises-brisbane/\">NYE cruise</a>."),
    ("Are the Brisbane NYE fireworks free to watch?",
     "Yes. The Lord Mayor's New Year's Eve Fireworks at South Bank are free and you don't need a ticket. South Bank has bag checks and a banned-items list (glass, alcohol, sharp items, unsealed drinks, scooters, bikes, pets, marquees and large structures). Queen's Wharf also had free, limited-capacity viewing in 2025 on a first-in basis."),
    ("How much does a New Year's Eve cruise on the Brisbane River cost?",
     "Published 2026 prices start at about $200 for an early fireworks cruise and run to about $240–$300 per adult for midnight cruises with food and drinks. MV Lady Brisbane offers child tickets, while most other NYE cruises are 18+. Boats sell out, so book early. See our <a href=\"/new-years-eve-cruises-brisbane/\">Brisbane NYE cruises</a> list."),
    ("Where can I have dinner with a fireworks view in Brisbane?",
     f"Howard Smith Wharves (Stanley, Greca, Yoko, Ciao Papi and Felons), River Quay at South Bank (OTTO, The Jetty, River Quay Fish and Popolo) and the Eagle Street riverfront (Blackbird, Supernormal and Babylon) all sit right on the river. Early sittings run from about $99 to $215pp and are cheaper than late sittings. See our <a href=\"/new-years-eve-dinner-brisbane/\">NYE dinners in Brisbane</a> list."),
    ("What time should I arrive at a free vantage point?",
     "In 2025 the fenced South Bank area opened at 9am, and the best riverfront spots fill through the afternoon. Areas close once they reach capacity, and in 2025 the area around the Brisbane sign at the Cultural Forecourt was closed. Kangaroo Point Cliffs and the City Botanic Gardens are popular too, so arrive by late afternoon for a good patch of grass."),
    ("Is there free public transport on New Year's Eve in Brisbane?",
     "In 2024 and 2025 all Translink buses, trains, ferries and trams were free from 8pm on New Year's Eve until 5:30am on New Year's Day, with extra trains between and after the fireworks. Ferries pause while the fireworks are on, and some terminals close for the night (QUT Gardens Point closed from 4pm in 2024). Check translink.com.au for the official 2026 arrangements closer to the date."),
    ("Can I bring alcohol to the Brisbane fireworks?",
     "Not to South Bank. South Bank Parklands is an alcohol-free site on New Year's Eve, except for people dining in a licensed restaurant or bar. Drinking in public places is generally not allowed in Queensland, and glass is banned at South Bank. If you want a drink with your fireworks, book a licensed venue, party or cruise."),
    ("What are the best family-friendly NYE options in Brisbane?",
     "The early fireworks at South Bank are made for families, so you can see a full show and be home before midnight. Family-friendly bookings include the early sittings at OTTO, Stanley, Ciao Papi and The Jetty, River Quay Fish's kids pricing, the MV Lady Brisbane cruise (children 4–17), the Story Bridge Adventure Climb's early family climb and the RQYS Family Night in Manly."),
    ("Is NYE in Brisbane the official Brisbane New Year's Eve website?",
     "No. NYE in Brisbane is an independent guide and event directory. The official event is the Lord Mayor's New Year's Eve Fireworks, produced by Brisbane City Council at South Bank. We bring together official vantage-point information and bookable dinners, cruises and parties so you can plan the whole night in one place."),
    ("How do I list my New Year's Eve event on NYE in Brisbane?",
     f"It's a one-off ${P} + GST fee with no commission, or ${T6} + GST for a Top 6 featured spot. Your event gets its own optimised page, a place in our directory and category pages, and a direct link to your booking page. <a href=\"/list-your-event/\">List your event here</a>."),
]


def faq_html(items):
    return "".join(f"<details><summary>{escape(q)}</summary><p>{a}</p></details>" for q, a in items)


def faq_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items
        ],
    }


TIMELINE = [
    ("Morning", "The fenced South Bank viewing area opens (9am in 2025). Bring water, hats and sunscreen: it's usually a hot day."),
    ("Afternoon", "Road closures start around South Brisbane and Kangaroo Point from about 4pm, then CBD streets from 5pm. Riverside venues open their doors."),
    ("Early evening", "Early dinner sittings and family sessions start along the river at South Bank, Howard Smith Wharves and Eagle Street."),
    ("Early fireworks", "The family-friendly early show over the Brisbane River. It was at 7:45pm in 2024 and 2025."),
    ("8:00pm", "Free Translink travel started at 8pm in 2024 and 2025, and ran until 5:30am on New Year's Day."),
    ("9pm & 11pm", "In 2025, drone shows lit up the sky over South Bank and Queen's Wharf between the two fireworks displays."),
    ("Midnight", f"The midnight fireworks welcome {NY}, launched along the river (from four precincts in 2025, including Howard Smith Wharves beside the Story Bridge)."),
    ("After midnight", "Extra trains and ferries take the crowds home. Roads reopen around 2am. Allow plenty of time and stay hydrated."),
]


def timeline_html():
    return '<div class="timeline">' + "".join(
        f'<div class="tl"><b>{t}</b><p>{d}</p></div>' for t, d in TIMELINE
    ) + "</div>"


VANTAGE = [
    ("Clem Jones Promenade & Riverside Green", "South Bank", "Front row to the river", "free", "Official hub; alcohol-free site with bag checks"),
    ("Cultural Forecourt & River Quay", "South Bank", "City skyline across the river", "free", "Recommended by South Bank; Brisbane sign area closed in 2025"),
    ("Kangaroo Point Cliffs", "Kangaroo Point", "Elevated view of the CBD and river", "free", "Hugely popular; arrive by late afternoon"),
    ("Queen's Wharf", "Brisbane City", "Right on the river", "check", "Free but limited capacity, first in, in 2025"),
    ("City Botanic Gardens", "Brisbane City", "River bend towards Kangaroo Point", "free", "Big lawns for picnics; close to Translink"),
    ("Captain Burke Park", "Kangaroo Point", "Under the Story Bridge", "free", "Story Bridge and Howard Smith Wharves fireworks up close"),
    ("Eagle Street riverwalk", "Brisbane City", "Story Bridge views", "free", "Next to riverfront bars and restaurants"),
    ("Howard Smith Wharves lawns", "Brisbane City", "Beside the Story Bridge", "check", "Walk-in lawn spaces at some venues; book for guaranteed seats"),
    ("Wilson Outlook Reserve", "Kangaroo Point", "Elevated, looking over the city", "free", "Smaller lookout; fills early"),
    ("Victoria Park", "Herston", "City skyline from the north", "free", "Space to spread out, away from the river crowds"),
    ("Highgate Hill Park", "Highgate Hill", "Panorama over West End and the CBD", "free", "Locals' favourite hilltop"),
    ("Mt Coot-tha Lookout", "Mt Coot-tha", "Whole-city panorama", "free", "About 15 minutes from the city; fireworks small but complete"),
    ("Manly Harbour", "Manly (Bayside)", "Local harbour fireworks", "free", "Bayside's own early and midnight fireworks in past years"),
    ("Redcliffe foreshore", "Redcliffe", "Moreton Bay", "check", "No public foreshore fireworks recently due to shorebird protections"),
]
PILL = {
    "free": '<span class="pill free">Free</span>',
    "free-t": '<span class="pill free">Free · ticket</span>',
    "paid": '<span class="pill paid">Paid ticket</span>',
    "check": '<span class="pill af">Check entry</span>',
}

def vantage_table(rows=None):
    rows = rows or VANTAGE
    body = "".join(
        f"<tr><td><b>{n}</b></td><td>{a}</td><td>{v}</td><td>{PILL[t]}</td><td class='muted'>{note}</td></tr>"
        for n, a, v, t, note in rows
    )
    return f"""<div class="table-wrap"><table><thead><tr><th>Vantage point</th><th>Area</th><th>View</th><th>Entry</th><th>Good to know</th></tr></thead>
<tbody>{body}</tbody></table></div>"""


# --------------------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------------------
def quick_form(fid, heading, prices=False):
    """Short listing form: event URL, company, contact, email, phone. Sends by email or WhatsApp."""
    pkg = (f'<fieldset class="qf-pkg full"><legend>Package</legend>'
           f'<label class="qf-opt"><input type="radio" name="package" value="Standard listing, ${P} + GST" checked>'
           f'<span><b>${P}</b><small>+ GST</small><em>Standard listing</em></span></label>'
           f'<label class="qf-opt qf-top6"><input type="radio" name="package" value="Top 6 featured, ${T6} + GST">'
           f'<span><b>${T6}</b><small>+ GST</small><em>Top 6 featured</em></span></label></fieldset>')
    sub = ("No commission. Live within one business day." if prices
           else f"From ${P} + GST. No commission. Live within one business day.")
    return f"""<form class="listing qf" id="{fid}" data-endpoint="{CONFIG['form_endpoint']}" data-payment="{CONFIG['payment_link']}" data-email="{CONFIG['contact_email']}">
<div class="qf-head full"><p class="qf-title" id="{fid}-title">{heading}</p><p class="qf-sub">{sub}</p></div>
{pkg}
<div class="full"><label for="{fid}-url">Event URL *</label><input id="{fid}-url" name="event_url" type="url" required placeholder="https://"></div>
<div class="full"><label for="{fid}-co">Company name *</label><input id="{fid}-co" name="company" required autocomplete="organization"></div>
<div class="full"><label for="{fid}-contact">Contact name *</label><input id="{fid}-contact" name="contact_name" required autocomplete="name"></div>
<div><label for="{fid}-email">Email *</label><input id="{fid}-email" name="email" type="email" required autocomplete="email"></div>
<div><label for="{fid}-phone">Phone *</label><input id="{fid}-phone" name="phone" type="tel" required autocomplete="tel"></div>
<input type="hidden" name="_subject" value="New {CONFIG['site_name']} listing request">
<input type="hidden" name="_template" value="table"><input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off" aria-hidden="true">
<div class="full"><button class="btn btn-primary" type="submit">Send my listing request →</button>
<p class="form-status muted" aria-live="polite"></p></div>
</form>"""


def page_home():
    featured = [e for e in EVENTS if e.get("featured")]
    rest = [e for e in EVENTS if not e.get("featured")]
    ordered = featured + rest
    n = len(EVENTS)
    body = f"""
<section class="hero"><canvas id="fw" aria-hidden="true"></canvas>{SKYLINE}
<div class="wrap">
<span class="eyebrow">Thursday 31 December {Y} · Brisbane River</span>
<h1>New Year's Eve Brisbane {Y}<br><span class="grad">fireworks, parties &amp; dinners</span></h1>
<p class="lead">The best NYE events in Brisbane in one place: river cruises, fireworks dinners, rooftop parties and every vantage point from South Bank to Kangaroo Point. Compare, choose and book your night to welcome {NY}.</p>
{countdown()}
<p class="cd-note">until the midnight fireworks over the Brisbane River</p>
<div class="cta-row"><a class="btn btn-primary" href="#directory">Browse {n} NYE events</a><a class="btn btn-ghost" href="/brisbane-fireworks-vantage-points/">Free vantage points</a></div>
<button type="button" class="list-pill" data-open-list><span class="list-pill-ic" aria-hidden="true">✦</span><span>List your event <b>from ${P} + GST</b></span></button>
</div></section>
<dialog class="list-modal" id="list-modal" aria-labelledby="hero-list-title">
<button type="button" class="list-close" data-close-list aria-label="Close">&times;</button>
{quick_form("hero-list", "List your NYE event")}
</dialog>

<div class="wrap"><div class="facts">
<div class="fact"><b>Early show</b><span>Family fireworks, 7:45pm in 2024 &amp; 2025</span></div>
<div class="fact"><b>Midnight</b><span>Main fireworks along the Brisbane River</span></div>
<div class="fact"><b>Free</b><span>South Bank entry, plus free Translink from 8pm (2025)</span></div>
<div class="fact"><b>{n}</b><span>bookable dinners, cruises, parties &amp; experiences</span></div>
</div></div>

{directory(ordered, f"Every Brisbane NYE {Y} event in one directory", "Filter by type, area or budget. Every listing shows what's included, which fireworks you'll see and a direct booking link.")}

{list_band()}

<section class="alt"><div class="wrap two">
<div><h2>Your NYE {Y} in Brisbane, <span class="grad">hour by hour</span></h2>
<p class="muted">Timings are based on 2024 and 2025 and are confirmed by Brisbane City Council closer to the night. Use this to plan when to arrive, eat and move.</p>
<a class="btn btn-ghost" href="/plan-your-night/">Full planning guide →</a></div>
{timeline_html()}
</div></section>

<section><div class="wrap">
<div class="section-head"><h2>Best Brisbane fireworks vantage points</h2><p>Free riverfront spots, lookouts and limited-capacity areas to watch the Brisbane New Year's Eve fireworks, with what you need to know about each one.</p></div>
{vantage_table(VANTAGE[:8])}
<p style="text-align:center;margin-top:24px"><a class="btn btn-ghost" href="/brisbane-fireworks-vantage-points/">See all vantage points →</a></p>
</div></section>

<section class="alt"><div class="wrap">
<div class="section-head"><h2>Find your kind of NYE</h2></div>
<div class="grid">
<div class="card"><h3><a href="/new-years-eve-dinner-brisbane/">🍽️ NYE dinners with fireworks views</a></h3><p>From $89 riverside feasts to $330 four-course dinners at OTTO and Howard Smith Wharves.</p><a href="/new-years-eve-dinner-brisbane/">Browse dinners →</a></div>
<div class="card"><h3><a href="/new-years-eve-cruises-brisbane/">🛥️ Brisbane River NYE cruises</a></h3><p>See the fireworks from the water, from early cruises to midnight party boats.</p><a href="/new-years-eve-cruises-brisbane/">Browse cruises →</a></div>
<div class="card"><h3><a href="/new-years-eve-parties-brisbane/">🎉 NYE parties &amp; rooftops</a></h3><p>Howard Smith Wharves, Kangaroo Point, Eagle Street and Valley rooftops.</p><a href="/new-years-eve-parties-brisbane/">Browse parties →</a></div>
<div class="card"><h3><a href="/family-new-years-eve-brisbane/">👨‍👩‍👧 Family-friendly NYE</a></h3><p>Free South Bank fireworks, early sittings, family cruises and bridge climbs.</p><a href="/family-new-years-eve-brisbane/">Browse family events →</a></div>
</div></div></section>

<section id="faq"><div class="wrap">
<div class="section-head"><h2>New Year's Eve Brisbane {Y}: FAQ</h2></div>
<div class="faq">{faq_html(FAQ)}</div>
</div></section>
"""
    return layout(
        "/",
        f"New Year's Eve Brisbane {Y}: Fireworks, Events & Dinners | NYE in Brisbane",
        f"Plan New Year's Eve in Brisbane {Y}: live countdown, South Bank fireworks times, the best vantage points and {n} bookable NYE dinners, river cruises and parties.",
        body,
        schema=[item_list(ordered, f"Brisbane New Year's Eve {Y} events"), faq_schema(FAQ),
                {"@context": "https://schema.org", "@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/",
                 "logo": URL + "/favicon.svg", "email": CONFIG["contact_email"]}],
    )


CATEGORY_PAGES = [
    {
        "path": "/new-years-eve-dinner-brisbane/",
        "filter": lambda e: "dining" in e["categories"] or "fine-dining" in e["categories"],
        "title": f"New Year's Eve Dinner Brisbane {Y}: Restaurants with Fireworks Views",
        "h1": f"New Year's Eve dinners in Brisbane {Y}",
        "desc": f"The best New Year's Eve dinners in Brisbane {Y}: riverside restaurants with fireworks views at South Bank, Howard Smith Wharves and Eagle Street, with prices and booking links.",
        "intro": "A riverfront table is the most comfortable way to watch the Brisbane fireworks: no hunting for grass, no crowds, and a long dinner while you wait for midnight. Early sittings usually catch the family fireworks and cost far less, while late sittings take you through to the midnight show.",
        "tips": ["Book early. Howard Smith Wharves and River Quay tables sell out well before December.", "Early sittings (about $99–$215pp) are the best-value way to get a river view.", "Ask whether your table is guaranteed a fireworks view or only the venue is.", "Allow extra travel time: road closures around South Brisbane start in the afternoon."],
    },
    {
        "path": "/new-years-eve-cruises-brisbane/",
        "filter": lambda e: "cruise" in e["categories"],
        "title": f"New Year's Eve Cruise Brisbane {Y}: River Fireworks Cruises",
        "h1": f"Brisbane River New Year's Eve cruises {Y}",
        "desc": f"Compare Brisbane River New Year's Eve cruises for {Y}: early fireworks cruises, midnight dinner cruises and party boats, with prices, departure points and inclusions.",
        "intro": "Being on the water puts you right in front of the fireworks launched along the river. Brisbane NYE cruises either catch the early show and return before 10pm, or head out in the evening and stay on the river for midnight. The river is closed to traffic around the launch sites during the displays, so return times depend on when it reopens.",
        "tips": ["Check whether the cruise covers the early show, midnight or both.", "Compare departure points: South Bank, New Farm, Hamilton and the City Botanic Gardens.", "Midnight cruises can return well after 12:30am, so plan your trip home.", "Most NYE cruises are 18+. MV Lady Brisbane is one of the few with child tickets."],
    },
    {
        "path": "/new-years-eve-parties-brisbane/",
        "filter": lambda e: "party" in e["categories"] or "rooftop" in e["categories"],
        "title": f"Brisbane NYE Parties {Y}: Best New Year's Eve Parties & Rooftops",
        "h1": f"The best New Year's Eve parties in Brisbane {Y}",
        "desc": f"Brisbane's best New Year's Eve parties for {Y}: Howard Smith Wharves, Kangaroo Point, Eagle Street riverside bars and Fortitude Valley rooftops, with prices, inclusions and tickets.",
        "intro": "From Howard Smith Wharves under the Story Bridge to the Kangaroo Point riverfront and the rooftops of Fortitude Valley, these are the best NYE parties in Brisbane. Some sit right on the river with a full view of the fireworks. Others are rooftops, clubs and pubs where midnight is just part of the night.",
        "tips": ["Many parties release tickets in tiers, so the first release is the cheapest.", "Check whether drinks are included or pay-as-you-go.", "Most parties are 18+ with ID checks.", "Riverfront venues at Howard Smith Wharves, Eagle Street and Kangaroo Point have the best fireworks views."],
    },
    {
        "path": "/family-new-years-eve-brisbane/",
        "filter": lambda e: "family" in e["categories"] or "vantage" in e["categories"],
        "title": f"Family New Year's Eve Brisbane {Y}: Kid-Friendly NYE & Early Fireworks",
        "h1": f"Family-friendly New Year's Eve in Brisbane {Y}",
        "desc": f"Kid-friendly ways to celebrate New Year's Eve {Y} in Brisbane: the free early fireworks at South Bank, family dinner sittings, family cruises and bridge climbs.",
        "intro": "Brisbane's early fireworks are made for kids, so you can see a full river show and be home in bed long before midnight. South Bank is free and has plenty of food, while early dinner sittings and family cruises give you a seat, toilets and a guaranteed view.",
        "tips": ["Aim for the early fireworks with younger kids (7:45pm in 2024 and 2025).", "South Bank is alcohol-free on the day, with bag checks and no scooters, bikes or pets.", "Pack hats, sunscreen, water, a picnic rug and ear protection for little ones.", "Agree on a meeting point in case anyone gets separated."],
    },
]


def page_category(c):
    events = [e for e in EVENTS if c["filter"](e)]
    events.sort(key=lambda e: (not e.get("featured"), e["price_from"] if e["price_from"] is not None else 1e9))
    tips = "".join(f"<li>{t}</li>" for t in c["tips"])
    body = f"""
<section class="hero small"><canvas id="fw" aria-hidden="true"></canvas>{SKYLINE}
<div class="wrap"><span class="eyebrow">NYE {Y} · Brisbane</span><h1>{c['h1']}</h1>
<p class="lead">{c['intro']}</p>{countdown(mini=True)}</div></section>
<section style="padding-bottom:0"><div class="wrap two">
<div class="panel"><h2 style="font-size:1.5rem">Booking tips</h2><ul class="ticks">{tips}</ul></div>
<div><h2 style="font-size:1.5rem">{len(events)} options, compared</h2><p class="muted">Every listing shows a "from" price, what's included and which fireworks you'll see. Prices are per person and based on published packages. Where 2026 pricing isn't out yet we show the 2025 price marked TBC, so always confirm with the venue.</p>
<a class="btn btn-primary" href="/list-your-event/">Add your venue: ${P} + GST</a></div>
</div></section>
{directory(events, c['h1'], 'Filter and sort to find your night.')}
{list_band()}"""
    return layout(
        c["path"], c["title"] + " | NYE in Brisbane", c["desc"], body,
        schema=[item_list(events, c["h1"]), breadcrumbs(("Home", "/"), (c["h1"], c["path"]))],
    )


def page_event(e):
    path = f"/events/{e['slug']}/"
    inc = "".join(f"<li>{escape(x)}</li>" for x in e["includes"])
    cats = ", ".join(CATEGORY_LABELS.get(c, c) for c in e["categories"])
    related = [x for x in EVENTS if x["slug"] != e["slug"] and (x["area"] == e["area"] or set(x["categories"]) & set(e["categories"]))][:3]
    offer = {"@type": "Offer", "url": e["url"], "priceCurrency": "AUD", "availability": "https://schema.org/InStock",
             "validFrom": f"{Y}-01-01"}
    if e["price_from"] is not None:
        offer["price"] = e["price_from"]
    schema = {
        "@context": "https://schema.org",
        "@type": "Event",
        "name": f"{e['name']} – New Year's Eve {Y}",
        "description": e["blurb"] + " Includes: " + "; ".join(e["includes"]) + ".",
        "startDate": f"{Y}-12-31",
        "endDate": f"{NY}-01-01",
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "image": [f"{URL}/og.png"],
        "location": {
            "@type": "Place", "name": e["venue"],
            "address": {"@type": "PostalAddress", "addressLocality": e["suburb"], "addressRegion": "QLD", "addressCountry": "AU"},
        },
        "organizer": {"@type": "Organization", "name": e["venue"].split(",")[0], "url": e["url"]},
        "offers": offer,
    }
    body = f"""
<section class="event-hero"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a> › <a href="/#directory">NYE events</a> › {escape(e['name'])}</nav>
<span class="eyebrow">New Year's Eve {Y} · {escape(e['suburb'])}</span>
<h1 style="font-size:clamp(2rem,5vw,3.4rem)">{escape(e['name'])}</h1>
<p class="lead muted" style="font-size:1.15rem;max-width:760px">{escape(e['blurb'])}</p>
</div></section>
<section style="padding-top:10px"><div class="wrap event-layout">
<div>
<div class="panel"><h2 style="font-size:1.5rem">What's included</h2><ul class="ticks">{inc}</ul></div>
<div class="prose" style="margin-top:30px">
<h2 style="font-size:1.5rem">About {escape(e['name'])}</h2>
<p>{escape(e['name'])} is at {escape(e['venue'])} in {escape(e['suburb'])} ({escape(e['area'])}). It's one of the {escape(cats.lower())} options for New Year's Eve {Y} in Brisbane. Fireworks: <b>{escape(e['fireworks'])}</b>. Age: <b>{escape(e['age'])}</b>.</p>
<p>Planning the rest of your night? Check the <a href="/plan-your-night/">fireworks timeline and transport tips</a> or compare <a href="/brisbane-fireworks-vantage-points/">vantage points along the river</a>.</p>
<p class="notice">Details are based on the venue's published NYE information and can change. Prices marked TBC are from the most recent published year. Confirm the price, times and inclusions with {escape(e['venue'].split(',')[0])} before booking. Are you the venue? <a href="/list-your-event/">Claim and upgrade this listing</a>.</p>
</div></div>
<aside class="side panel">
<div class="price" style="font-size:2rem">{"Free" if e['price_from']==0 else money(e['price_from']) if e['price_from'] else "TBA"}<small>{escape(e['price_text'])}</small></div>
<dl><dt>Date</dt><dd>Thursday 31 December {Y}</dd><dt>Time</dt><dd>{escape(e['time'])}</dd>
<dt>Where</dt><dd>{escape(e['venue'])}</dd><dt>Fireworks</dt><dd>🎆 {escape(e['fireworks'])}</dd><dt>Age</dt><dd>{escape(e['age'])}</dd></dl>
<a class="btn btn-primary" style="width:100%;justify-content:center" href="{e['url']}" target="_blank" rel="noopener sponsored">Book with the venue →</a>
<div style="margin-top:20px">{countdown(mini=True)}</div>
</aside>
</div></section>
<section class="alt"><div class="wrap"><div class="section-head"><h2>You might also like</h2></div>
<div class="grid">{''.join(card(x, i) for i, x in enumerate(related))}</div></div></section>
{list_band()}"""
    return layout(
        path,
        (f"{e['name']} {Y}" if "NYE" in e["name"] or "New Year" in e["name"] else f"{e['name']} NYE {Y}")
        + f" – {e['suburb']} | NYE in Brisbane",
        f"{e['name']} New Year's Eve {Y} in {e['suburb']}, Brisbane: {e['price_text']}. {e['blurb']}"[:300],
        body, og_type="article", active="/#directory",
        schema=[schema, breadcrumbs(("Home", "/"), ("NYE events", "/#directory"), (e["name"], path))],
    )


def page_vantage():
    vp = [e for e in EVENTS if "vantage" in e["categories"]]
    faq = FAQ[1:3] + FAQ[5:6] + FAQ[7:8]
    body = f"""
<section class="hero small"><canvas id="fw" aria-hidden="true"></canvas>{SKYLINE}
<div class="wrap"><span class="eyebrow">NYE {Y} · Free &amp; ticketed</span>
<h1>Brisbane fireworks vantage points {Y}</h1>
<p class="lead">Where to watch the Brisbane New Year's Eve fireworks: South Bank, Kangaroo Point Cliffs, the City Botanic Gardens, Story Bridge views and hilltop lookouts, plus which ones fill first.</p></div></section>
<section><div class="wrap">
<div class="section-head"><h2>Vantage points at a glance</h2><p>Capacity and entry conditions are set by Brisbane City Council, South Bank Corporation and Queensland Police each year. Check official updates on the day, as areas close once they're full. Victoria Bridge and the Kangaroo Point Green Bridge were not available for viewing in 2025.</p></div>
{vantage_table()}
</div></section>
{directory(vp, "Book a unique fireworks view", "Skip the picnic-rug scramble: watch from a kayak on the river or from the top of the Story Bridge.", show_filters=False)}
<section class="alt"><div class="wrap prose">
<h2>How to choose a vantage point</h2>
<p><b>For the full official show</b>, head to South Bank: Clem Jones Promenade, Riverside Green, the Cultural Forecourt and River Quay put you right on the river.</p>
<p><b>For the classic skyline shot</b>, the Kangaroo Point Cliffs look straight across the river to the CBD, and Wilson Outlook Reserve gives you a little extra height.</p>
<p><b>To be close to the Story Bridge</b>, try Captain Burke Park, the Eagle Street riverwalk or the Howard Smith Wharves lawns. In 2025 fireworks launched from Howard Smith Wharves, right beside the bridge.</p>
<p><b>For space and a quieter night</b>, go up high: Mt Coot-tha Lookout, Highgate Hill Park or Victoria Park show the whole city, with the fireworks smaller but complete.</p>
<p><b>Out of the city</b>, Manly Harbour on the bayside has run its own early and midnight fireworks in past years. Redcliffe has not had public foreshore fireworks recently because of shorebird protections.</p>
<p><b>With kids</b>, make the early fireworks your main event, and pick a spot close to food, toilets and a Translink stop.</p>
<h2>What to bring</h2>
<ul><li>Picnic rug and low chair</li><li>Water in a sealed bottle, snacks, hats and sunscreen. Brisbane NYE is often over 30°C</li><li>Charged phone and a power bank</li><li>Insect repellent and a light rain jacket for summer storms</li><li>No glass or alcohol at South Bank. Check the banned-items list before you go</li></ul>
</div></section>
<section id="faq"><div class="wrap"><div class="section-head"><h2>Vantage point FAQ</h2></div><div class="faq">{faq_html(faq)}</div></div></section>
{list_band()}"""
    return layout(
        "/brisbane-fireworks-vantage-points/",
        f"Brisbane Fireworks New Year's Eve {Y}: Best Vantage Points | NYE in Brisbane",
        f"The best places to watch the Brisbane New Year's Eve fireworks in {Y}: South Bank, Kangaroo Point Cliffs, City Botanic Gardens, Story Bridge views and Mt Coot-tha, plus when to arrive.",
        body, schema=[faq_schema(faq), item_list(vp, "Bookable fireworks experiences"),
                      breadcrumbs(("Home", "/"), ("Vantage points", "/brisbane-fireworks-vantage-points/"))],
    )


def page_plan():
    faq = [FAQ[0], FAQ[6], FAQ[7], FAQ[8]]
    body = f"""
<section class="hero small"><canvas id="fw" aria-hidden="true"></canvas>{SKYLINE}
<div class="wrap"><span class="eyebrow">Planning guide</span>
<h1>Plan your Brisbane NYE {Y}</h1>
<p class="lead">Fireworks times, the run sheet for the night, free Translink travel, road closures, accessibility and what to bring.</p>
{countdown(mini=True)}</div></section>
<section><div class="wrap two" style="align-items:start">
<div><h2>Fireworks times &amp; the night's schedule</h2><p class="muted">Times are based on 2024 and 2025. Brisbane City Council publishes the final {Y} program closer to New Year's Eve.</p></div>
{timeline_html()}
</div></section>
<section class="alt" id="transport"><div class="wrap prose">
<h2>Getting there: public transport</h2>
<p>Public transport is the easiest way to get to and from the river on New Year's Eve. In 2024 and 2025 all Translink buses, trains, ferries and trams were free from 8pm on 31 December until 5:30am on 1 January, with extra trains running between the two fireworks shows and after midnight. South Brisbane, South Bank and Central stations get extremely busy.</p>
<ul><li>Plan your trip on <a href="https://translink.com.au" rel="noopener" target="_blank">translink.com.au</a> and check the special New Year's Eve service changes.</li>
<li>CityCat and cross-river ferries pause while the fireworks are on, and some terminals close for the evening (QUT Gardens Point closed from 4pm in 2024).</li>
<li>Have a back-up stop in mind. Walking 10–15 minutes to a quieter station or bus stop often saves an hour.</li>
<li>After midnight, expect queues. Stay for a drink or snack and leave once the first wave has gone.</li></ul>
<h2 id="roads">Road closures &amp; driving</h2>
<p>In 2025, streets around South Brisbane and Kangaroo Point, including parts of Grey, Melbourne, Stanley and Ernest streets, closed from 4pm on 31 December until about 2am. CBD streets near the river, including parts of North Quay, Adelaide, George, Elizabeth and William streets, closed from 5pm, and Gardens Point Road was under traffic control from 7:30pm. Victoria Bridge closes to pedestrians during the displays. The South Bank car park needed a pre-booked reservation in 2025. If you have to drive, park well outside the closure zone and finish the trip by public transport.</p>
<h2 id="boating">Boating on the river</h2>
<p>The Brisbane River is closed to boats around the launch sites during the fireworks, and private vessels must follow Maritime Safety Queensland and police directions. For most people a licensed <a href="/new-years-eve-cruises-brisbane/">NYE cruise</a> or a guided kayak tour is the easiest way to see the show from the water.</p>
<h2 id="accessibility">Accessibility</h2>
<p>South Bank Parklands is largely flat with step-free paths along the riverfront, but it gets very crowded. Arrive early, plan your exit and check the official event page for accessibility information. Many of the riverside venues in our directory have step-free access. Contact the venue to confirm.</p>
<h2>Safety &amp; wellbeing</h2>
<ul><li>Drink plenty of water. Brisbane NYE is usually hot and humid, with a chance of evening storms.</li><li>Agree on a meeting point with your group.</li><li>Follow police and staff directions. Areas close when full.</li><li>Look after your mates, and get help from first-aid stations if you need it.</li></ul>
</div></section>
<section id="faq"><div class="wrap"><div class="section-head"><h2>Planning FAQ</h2></div><div class="faq">{faq_html(faq)}</div></div></section>
{list_band()}"""
    return layout(
        "/plan-your-night/",
        f"Brisbane NYE {Y} Fireworks Times, Transport & Road Closures | NYE in Brisbane",
        f"Brisbane New Year's Eve {Y} planning guide: South Bank fireworks times, the schedule for the night, free Translink travel, road closures, accessibility and what to bring.",
        body, schema=[faq_schema(faq), breadcrumbs(("Home", "/"), ("Plan your night", "/plan-your-night/"))],
    )


def page_list():
    p = CONFIG["listing_price"]
    faq = [
        ("What do I get for $" + str(p) + " + GST?", "A dedicated event page built for search, with Google Event structured data. You also get a listing in our main directory and the matching category pages (dinners, cruises, parties, family), a direct link to your own booking page, and edits until 31 December."),
        ("What is the Top 6 package?", "For $" + T6 + " + GST your event takes one of only six featured spots at the top of the home page and the directory, with a Featured badge, top placement on its category pages and everything in the standard listing. Spots are first come, first served."),
        ("Why should I list now rather than in December?", "Search interest in Brisbane New Year's Eve builds from October and peaks in the final weeks of December. Listing early means your page is live and indexed by Google for the whole season, not just the last-minute rush. New pages can take days or weeks to rank, so the earlier you're in, the more of the season you capture. It's the same $" + str(p) + " + GST whenever you list."),
        ("Do you take commission on bookings?", "No. Guests book directly with you through your own link, and you keep 100% of every ticket."),
        ("How long does my listing stay live?", f"Your listing stays live until New Year's Day {NY}, then rolls into our archive. Previous listers get first right to renew for next year."),
        ("How fast will my listing go live?", "Usually within one business day of payment. We'll email you the link."),
        ("Can I update prices or details?", "Yes. Email us any changes (sold-out tiers, price releases, new acts) and we'll update your page."),
    ]
    body = f"""
<section class="hero small hero--form"><canvas id="fw" aria-hidden="true"></canvas>{SKYLINE}
<div class="wrap hero-split"><div class="hero-copy"><span class="eyebrow">For venues, promoters &amp; cruise operators</span>
<h1>List your New Year's Eve event</h1>
<p class="lead">October, November and December are when Brisbane searches for its New Year's Eve plans. Put your NYE {Y} event in front of people typing "New Year's Eve Brisbane", "NYE Brisbane", "NYE dinner Brisbane" and "New Year's Eve cruise Brisbane" while they're choosing where to spend the night.</p>
{countdown(mini=True)}
<p class="cd-note" style="margin-top:0">left to sell. The NYE search season is on now.</p>
<div class="cta-row"><a class="btn btn-primary" href="#form">List my event: ${p} + GST</a><a class="btn btn-ghost" href="#season">Why now?</a></div></div>
{quick_form("form", "Choose your package", prices=True)}
</div></section>
{season_section(p)}
<section><div class="wrap two" style="align-items:start">
<div>
<h2>Why list with <span class="grad">NYE in Brisbane</span>?</h2>
<ul class="ticks">
<li><b>High-intent visitors.</b> People only visit a NYE guide when they're about to book.</li>
<li><b>Your own SEO page.</b> Each event gets a dedicated page with Google Event schema, which can make it eligible for event rich results.</li>
<li><b>Listed where people browse.</b> You appear in the main directory plus every matching category: dinners, cruises, parties and family.</li>
<li><b>Zero commission.</b> Guests click straight through to your booking page.</li>
<li><b>Updates until NYE.</b> Change prices, add tiers or mark sold-out tiers whenever you like.</li>
<li><b>Our name is the search.</b> NYE in Brisbane is built around the exact phrases people type into Google, so every page targets them.</li>
<li><b>Countdown traffic.</b> Interest builds from October and peaks in December, right when you're selling.</li>
</ul>
</div>
<div class="pricing-stack">
<div class="pricing">
<span class="eyebrow">NYE {Y} listing</span>
<div class="amount"><sup>$</sup>{p}</div>
<p class="muted">AUD + GST · one-off · no commission</p>
<ul class="ticks">
<li>Dedicated event page + Google Event schema</li>
<li>Directory &amp; category page placement</li>
<li>Direct "Book" button to your site</li>
<li>Unlimited edits until 31 Dec {Y}</li>
<li>Live within 1 business day</li>
</ul>
<a class="btn btn-primary" href="#form" style="width:100%;justify-content:center">List my event →</a>
</div>
<div class="pricing top6">
<span class="eyebrow">Top 6 featured · only 6 spots</span>
<div class="amount"><sup>$</sup>{T6}</div>
<p class="muted">AUD + GST · one-off · no commission</p>
<ul class="ticks">
<li>One of 6 featured spots at the top of the home page</li>
<li>Top of the directory &amp; your category pages</li>
<li>Featured badge on your listing</li>
<li>Everything in the standard listing</li>
<li>First come, first served</li>
</ul>
<a class="btn btn-primary" href="#form" style="width:100%;justify-content:center">Get a Top 6 spot →</a>
</div>
</div>
</div></section>
<section><div class="wrap"><div class="section-head"><h2>Listing FAQ</h2></div><div class="faq">{faq_html(faq)}</div></div></section>"""
    service = {
        "@context": "https://schema.org", "@type": "Service", "name": f"NYE {Y} event listing",
        "provider": {"@type": "Organization", "name": CONFIG["site_name"], "url": URL + "/"},
        "areaServed": "Brisbane, QLD",
        "offers": [{"@type": "Offer", "name": "Standard listing", "price": p, "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": p, "priceCurrency": "AUD", "valueAddedTaxIncluded": False}},
                   {"@type": "Offer", "name": "Top 6 featured", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "url": URL + "/list-your-event/", "priceSpecification": {"@type": "PriceSpecification", "price": CONFIG["top6_price"], "priceCurrency": "AUD", "valueAddedTaxIncluded": False}}],
    }
    return layout(
        "/list-your-event/",
        f"List Your New Year's Eve Event in Brisbane – ${p} + GST | NYE in Brisbane",
        f"Promote your Brisbane New Year's Eve {Y} party, dinner or cruise. ${p} + GST flat fee or ${T6} + GST for a Top 6 spot, no commission: a dedicated SEO event page, directory placement and a direct booking link.",
        body, schema=[service, faq_schema(faq), breadcrumbs(("Home", "/"), ("List your event", "/list-your-event/"))],
    )


def page_404():
    body = f"""<section class="hero small"><canvas id="fw" aria-hidden="true"></canvas>{SKYLINE}<div class="wrap">
<h1>This page fizzled out</h1><p class="lead">The page you're after isn't here, but the fireworks still are.</p>{countdown()}
<div class="cta-row"><a class="btn btn-primary" href="/">Back to all NYE events</a></div></div></section>"""
    return layout("/404.html", "Page not found | NYE in Brisbane", "Page not found.", body).replace(
        'content="index,follow', 'content="noindex,follow')


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#07061a"/><g stroke-linecap="round" stroke-width="4"><path d="M32 32 32 8" stroke="#ffc94d"/><path d="M32 32 53 20" stroke="#ff4fa3"/><path d="M32 32 53 44" stroke="#8b5cff"/><path d="M32 32 32 56" stroke="#41e3ff"/><path d="M32 32 11 44" stroke="#ffc94d"/><path d="M32 32 11 20" stroke="#ff4fa3"/></g><circle cx="32" cy="32" r="5" fill="#fff"/></svg>"""

OG_HTML = f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;700&family=Playfair+Display:wght@800&display=swap" rel="stylesheet">
<style>body{{margin:0;width:1200px;height:630px;background:radial-gradient(ellipse at 50% 120%,#2a1a6b,transparent 60%),radial-gradient(ellipse at 85% 0%,#3a0f4d,transparent 55%),#07061a;color:#fff;font-family:Inter,sans-serif;position:relative;overflow:hidden}}
.t{{position:absolute;left:70px;top:90px;right:70px}}h1{{font-family:'Playfair Display',serif;font-size:96px;margin:0;line-height:1}}
.g{{background:linear-gradient(120deg,#ffc94d,#ff4fa3 50%,#8b5cff);-webkit-background-clip:text;color:transparent}}
p{{font-size:34px;color:#cfc9ff;margin:24px 0 0}}.b{{display:inline-block;margin-top:30px;padding:12px 26px;border-radius:99px;background:linear-gradient(120deg,#ffc94d,#ff4fa3);color:#14062b;font-weight:700;font-size:26px}}
.s{{position:absolute;bottom:0;left:0;width:100%}}.dot{{position:absolute;border-radius:50%}}</style></head><body>
<div class="t"><h1>NYE <span class="g">in Brisbane</span></h1><p>Fireworks · Cruises · Dinners · Parties<br>New Year's Eve {Y} on the Brisbane River</p><span class="b">Countdown to {NY} →</span></div>
{SKYLINE.replace('class="skyline"', 'class="s"')}
<script>for(let k=0;k<4;k++){{const cx=830+k*95,cy=90+(k%2)*110,c=['#ffc94d','#ff4fa3','#8b5cff','#41e3ff'][k];for(let i=0;i<48;i++){{const a=i/48*6.283,r=30+Math.random()*40,d=document.createElement('div');d.className='dot';d.style.cssText=`left:${{cx+Math.cos(a)*r}}px;top:${{cy+Math.sin(a)*r}}px;width:4px;height:4px;background:${{c}};box-shadow:0 0 8px ${{c}}`;document.body.appendChild(d)}}}}</script>
</body></html>"""


def build():
    if OUT.exists():
        og_keep = (OUT / "og.png").read_bytes() if (OUT / "og.png").exists() else None
        shutil.rmtree(OUT)
    else:
        og_keep = None
    OUT.mkdir()
    pages = {"/": page_home(), "/brisbane-fireworks-vantage-points/": page_vantage(),
             "/plan-your-night/": page_plan(), "/list-your-event/": page_list()}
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
    (OUT / "favicon.svg").write_text(FAVICON)
    (OUT / "og.html").write_text(OG_HTML)
    if og_keep:
        (OUT / "og.png").write_bytes(og_keep)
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
