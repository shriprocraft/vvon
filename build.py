"""
VVON static site builder.

Generates every page from one shared layout so the header, footer, SEO tags and
structured data stay consistent. Run:  python build.py
Output is written in place (index.html, services/index.html, ...), preserving the
live site's URL structure: /, /services, /about-us, /get-a-quote, /blog, /blank,
/post/<slug>.
"""
import html
import json
import os
import re
import shutil
import struct
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://www.vvon.in"
SITE_NAME = "VVON"
IMG_DIR = os.path.join(ROOT, "assets", "img")
ASSET_VER = "7"

PHONE_HQ = "+91 91592 36999"
PHONE_HQ_TEL = "+919159236999"
PHONE_QUOTE = "98422 10045"
PHONE_QUOTE_TEL = "+919842210045"
EMAIL = "vvondm@gmail.com"
# Locations. Keep each address under its own heading; never merge or swap them.
# HOUSE ADDRESS: paste the client's house address lines here. While the list is
# empty, the House Address section is hidden everywhere (no placeholder is shown).
HOUSE_ADDRESS_LINES = []
LOCATIONS = [
    ("head-office", "Head Office", "VVON Head Office",
     ["7-126-A15, Sydney Sixer,", "Near Rainbow City,", "Keeranatham Road,", "Coimbatore, Tamil Nadu &ndash; 641035."]),
    ("house-address", "House Address", "", HOUSE_ADDRESS_LINES),
    ("warehouse", "Warehouse", "VVON Warehouse",
     ["A1, Freshetarian Farm Land,", "Sundarapuri Town, 3rd Street,", "Chinnavedampatti PO,", "Coimbatore, Tamil Nadu &ndash; 641049."]),
]
LOCATIONS = [loc for loc in LOCATIONS if loc[3]]


def address_html(name, lines):
    first = f"<strong>{name}</strong><br>" if name else ""
    return f'<address>{first}{"<br>".join(lines)}</address>'


FACEBOOK ="https://www.facebook.com/profile.php?id=61578301455535"
INSTAGRAM = "https://www.instagram.com/vvon_2004/"

# AI-generated concept renders are labelled on the page.
RENDERS = {"hero-villa", "residential-interior", "commercial-interior", "commercial-exterior",
           "home-theater", "modular-kitchen", "civil-construction", "front-elevation"}

ARROW = '<span class="arrow" aria-hidden="true">&rarr;</span>'


def esc(s):
    return html.escape(s, quote=True)


_dims = {}


def webp_size(path):
    """Return (width, height) of a WebP file by reading its header.

    Pure standard library, so the build runs on any Python 3 (including Vercel's
    Linux build image) without installing Pillow.
    """
    with open(path, "rb") as f:
        head = f.read(30)
    if len(head) < 30 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        raise ValueError(f"not a WebP file: {path}")
    chunk = head[12:16]
    if chunk == b"VP8X":  # extended: 24-bit canvas width-1 / height-1
        w = int.from_bytes(head[24:27], "little") + 1
        h = int.from_bytes(head[27:30], "little") + 1
    elif chunk == b"VP8 ":  # lossy: 14-bit dimensions after the start code
        if head[23:26] != b"\x9d\x01\x2a":
            raise ValueError(f"bad VP8 start code: {path}")
        w, h = struct.unpack("<HH", head[26:30])
        w, h = w & 0x3FFF, h & 0x3FFF
    elif chunk == b"VP8L":  # lossless: packed 14-bit width-1 / height-1
        if head[20] != 0x2F:
            raise ValueError(f"bad VP8L signature: {path}")
        bits = int.from_bytes(head[21:25], "little")
        w = (bits & 0x3FFF) + 1
        h = ((bits >> 14) & 0x3FFF) + 1
    else:
        raise ValueError(f"unsupported WebP chunk {chunk!r}: {path}")
    return w, h


def dims(name):
    if name not in _dims:
        _dims[name] = webp_size(os.path.join(IMG_DIR, f"{name}-1600.webp"))
    return _dims[name]


def img(name, alt, sizes="100vw", eager=False, tag=True, cls=""):
    w, h = dims(name)
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    label = '<span class="render-tag">Concept render</span>' if (tag and name in RENDERS) else ""
    c = f' class="{cls}"' if cls else ""
    return (f'<img{c} src="/assets/img/{name}-1600.webp" '
            f'srcset="/assets/img/{name}-800.webp 800w, /assets/img/{name}-1600.webp 1600w" '
            f'sizes="{sizes}" width="{w}" height="{h}" alt="{esc(alt)}" {load} decoding="async">{label}')


def icon(name):
    paths = {
        "pin": '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
        "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
        "phone": '<path d="M5 4h3l2 5-2.5 1.5a11 11 0 0 0 6 6L15 14l5 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    }
    return (f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths[name]}</svg>')


NAV = [("/", "Home"), ("/services", "Services"), ("/about-us", "About Us"),
       ("/blog", "Blogs"), ("/get-a-quote", "Contact Us")]


def header(active, overlay=False):
    links = "".join(
        f'<li><a href="{href}"{" aria-current=\"page\"" if href == active else ""}>{label}</a></li>'
        for href, label in NAV)
    cls = "site-header site-header--overlay" if overlay else "site-header"
    return f'''<a class="skip-link" href="#main">Skip to content</a>
<header class="{cls}">
  <div class="container nav">
    <a class="brand" href="/" aria-label="VVON home">VVON</a>
    <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="nav-links"><span></span><span></span><span></span></button>
    <ul class="nav-links" id="nav-links">
      {links}
      <li><a class="btn nav-cta" href="/get-a-quote">Get a Quote</a></li>
    </ul>
  </div>
</header>'''


FOOTER = f'''<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand" href="/">VVON</a>
        <p>Complete A&ndash;Z interior &amp; exterior solutions for residential and commercial projects. Established 2004.</p>
      </div>
      <nav class="footer-col" aria-label="Footer">
        <h2>Explore</h2>
        <ul>
          <li><a href="/">Home</a></li>
          <li><a href="/services">Services</a></li>
          <li><a href="/about-us">About Us</a></li>
          <li><a href="/blog">Blogs</a></li>
          <li><a href="/get-a-quote">Contact Us</a></li>
        </ul>
      </nav>
      <div class="footer-col">
        <h2>Contact</h2>
        <ul>
          <li><a href="tel:{PHONE_HQ_TEL}">{PHONE_HQ}</a></li>
          <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2>Socials</h2>
        <ul>
          <li><a href="{FACEBOOK}" target="_blank" rel="noopener">Facebook</a></li>
          <li><a href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h2>Inquiries</h2>
        <p>Ready to discuss your project?</p>
        <a class="btn" href="/get-a-quote">Get a Quote {ARROW}</a>
      </div>
    </div>
    <div class="footer-locations" aria-label="Our locations">
      {"".join(f'<div class="footer-col footer-loc" id="footer-{key}"><h2>{heading}</h2>{address_html(name, lines)}</div>' for key, heading, name, lines in LOCATIONS)}
    </div>
    <div class="footer-bottom">
      <span>&copy; <span data-year>2026</span> VVON. All rights reserved.</span>
      <a href="#main">Back to top &uarr;</a>
    </div>
  </div>
</footer>'''

ORG_LD = {
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "WebSite", "@id": f"{SITE}/#website", "name": SITE_NAME, "url": SITE},
        {
            "@type": "HomeAndConstructionBusiness",
            "@id": f"{SITE}/#business",
            "name": SITE_NAME,
            "url": SITE,
            "description": "Complete A–Z interior and exterior solutions for residential and commercial projects.",
            "foundingDate": "2004",
            "telephone": PHONE_HQ_TEL,
            "email": EMAIL,
            "image": f"{SITE}/assets/img/hero-villa-1600.webp",
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "7-126-A15, Sydney Sixer, Near Rainbow City, Keeranatham Road",
                "addressLocality": "Coimbatore",
                "postalCode": "641035",
                "addressRegion": "Tamil Nadu",
                "addressCountry": "IN",
            },
            "areaServed": "Coimbatore",
            "sameAs": [FACEBOOK, INSTAGRAM],
        },
    ],
}


def page(path, title, description, body, active, overlay=False, og_image="hero-villa",
         extra_ld=None, robots="index,follow", canonical=None):
    canonical = canonical or (SITE + (path if path != "/" else ""))
    ld = [ORG_LD] + ([extra_ld] if extra_ld else [])
    ld_html = "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    return f'''<!doctype html>
<html lang="en-IN" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:type" content="website">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE}/assets/img/{og_image}-1600.webp">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Inter+Tight:wght@400;500;600&display=swap">
<link rel="stylesheet" href="/assets/css/styles.css?v={ASSET_VER}">
{ld_html}
</head>
<body>
{header(active, overlay)}
<main id="main">
{body}
</main>
{FOOTER}
<script src="/assets/js/config.js?v={ASSET_VER}"></script>
<script src="/assets/js/main.js?v={ASSET_VER}" defer></script>
</body>
</html>
'''


# ---------------------------------------------------------------- shared blocks
STATS = '''<div class="stats reveal" role="list" aria-label="VVON at a glance">
  <div class="stat" role="listitem"><div class="stat__num" data-count="21" data-suffix="+">21+</div><div class="stat__label">Years of Experience</div></div>
  <div class="stat" role="listitem"><div class="stat__num" data-count="60">60</div><div class="stat__label">Projects Completed</div></div>
  <div class="stat" role="listitem"><div class="stat__num" data-count="7">7</div><div class="stat__label">Ongoing Projects</div></div>
</div>'''

TESTIMONIALS = [
    ("Aru Mugam",
     "Working with VVON was a truly stress-free experience. From day one, they understood exactly what we needed and came up with smart, practical solutions that made a big difference. Their interior and exterior work was not only neat and stylish but also well thought out. What stood out most was their punctuality—they stuck to the promised timeline without compromising on quality. It’s rare to find a team that’s this committed, transparent, and easy to work with. We’re genuinely happy with the outcome and would gladly recommend them to others."),
    ("Prabhu B",
     "We are extremely satisfied with the services provided by VVON team. Their team showcased excellent professionalism, from the initial consultation to the final execution. Every aspect of the project—both interior and exterior—was handled with precision and attention to detail. What impressed us most was their commitment to timely delivery and their ability to provide practical, tailor-made solutions that perfectly matched our requirements. Highly recommended for anyone looking for quality construction and design services backed by reliability and innovation."),
]


def testimonials_section(eyebrow="Testimonials", heading="What Our Clients Say", soft=True):
    items = "".join(f'''<figure class="quote reveal reveal-d{i + 1}">
      <div class="quote__mark" aria-hidden="true">&ldquo;</div>
      <blockquote><p>{esc(text)}</p></blockquote>
      <figcaption><span class="avatar" aria-hidden="true">{name[0]}</span><span>{esc(name)}<small>VVON client</small></span></figcaption>
    </figure>''' for i, (name, text) in enumerate(TESTIMONIALS))
    return f'''<section class="section{" section--soft" if soft else ""}" aria-labelledby="t-head">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">{eyebrow}</span><h2 class="h2" id="t-head">{heading}</h2></div>
    </div>
    <div class="quotes">{items}</div>
  </div>
</section>'''


VALUES_BAND = f'''<section class="section--tight">
  <div class="container">
    <div class="band reveal">
      <span class="eyebrow" style="color:rgba(255,255,255,.6)">Our commitment</span>
      <h2 class="h2">We Understand. We Design.<br>We Transform.</h2>
      <p class="lead measure">We bring together creative ideas, innovative designs and expert execution to transform residential and commercial spaces into environments that reflect your lifestyle, personality and business needs.</p>
      <div class="values" aria-label="Our values"><span>Creativity</span><span>Innovation</span><span>Quality</span><span>Functionality</span><span>Comfort</span><span>Customer Satisfaction</span></div>
      <div class="btn-row"><a class="btn btn--light" href="/get-a-quote">Get a Quote {ARROW}</a><a class="btn btn--ghost-light" href="/services">Explore Our Services</a></div>
    </div>
  </div>
</section>'''


def field(name, label, rule, ftype="text", required=True, placeholder="", auto="", full=False, inputmode=""):
    req = '<span class="req" aria-hidden="true">*</span>' if required else ' <span class="opt">(optional)</span>'
    attrs = f' autocomplete="{auto}"' if auto else ""
    attrs += f' inputmode="{inputmode}"' if inputmode else ""
    return f'''<div class="field{" full" if full else ""}">
      <label for="{name}-{{fid}}">{label}{req}</label>
      <input id="{name}-{{fid}}" name="{name}" type="{ftype}" data-rule="{rule}" data-label="{label}" placeholder="{placeholder}"{attrs}{" required" if required else ""} aria-describedby="{name}-{{fid}}-err">
      <div class="field__error" id="{name}-{{fid}}-err"></div>
    </div>'''


def enquiry_form(kind, fid, submit_label, last_name=False):
    rows = [field("first_name", "First name", "name", placeholder="e.g. Priya", auto="given-name")]
    if last_name:
        rows.append(field("last_name", "Last name", "name", placeholder="e.g. Raman", auto="family-name"))
    rows.append(field("phone", "Phone", "phone", ftype="tel", placeholder="e.g. 98422 10045", auto="tel", inputmode="tel"))
    rows.append(field("email", "Email", "email", ftype="email", required=False, placeholder="e.g. name@example.com", auto="email",
                      full=not last_name))
    if last_name:
        rows.append('''<div class="field full">
      <label for="project_type-{fid}">Project type <span class="opt">(optional)</span></label>
      <select id="project_type-{fid}" name="project_type">
        <option value="">Select a project type</option>
        <option>Residential &ndash; Interior</option>
        <option>Residential &ndash; Exterior</option>
        <option>Residential &ndash; Complete home</option>
        <option>Commercial &ndash; Interior</option>
        <option>Commercial &ndash; Exterior</option>
        <option>Commercial &ndash; Complete project</option>
        <option>Not sure yet</option>
      </select>
    </div>''')
        rows.append('''<div class="field full">
      <label for="message-{fid}">Tell us about your project <span class="opt">(optional)</span></label>
      <textarea id="message-{fid}" name="message" maxlength="1500" placeholder="e.g. 3BHK home interiors in Saravanampatti, looking to start in two months"></textarea>
    </div>''')
    body = "\n".join(rows).replace("{fid}", fid)
    return f'''<form class="form-card" data-enquiry="{kind}" novalidate>
    <div class="form-grid">
    {body}
    </div>
    <input class="hp" type="text" name="company_website" tabindex="-1" autocomplete="off" aria-hidden="true">
    <div class="form-actions"><button class="btn" type="submit">{submit_label} {ARROW}</button></div>
    <p class="form-note">Fields marked <span style="color:var(--err)">*</span> are required. We use your details only to respond to your enquiry.</p>
  </form>'''


# ---------------------------------------------------------------- HOME
HOME_CARDS = [
    ("residential-interior", "Residential", "Residential Interior Solutions",
     "Complete home interiors, from living rooms and bedrooms to modular kitchens and home theatres. Comfortable, functional spaces that reflect your lifestyle.",
     "/services#residential-interior", "Contemporary home living and dining room with walnut panelling and warm lighting"),
    ("front-elevation", "Residential", "Residential Exterior Solutions",
     "Front elevations, sit-outs and landscaped outdoor areas that combine curb appeal with everyday practicality.",
     "/services#residential-exterior", "Modern residence front elevation with wooden louvers and stone cladding at dusk"),
    ("commercial-interior", "Commercial", "Commercial Interior Solutions",
     "Professional offices, showrooms and retail spaces planned around how your team and customers use them.",
     "/services#commercial-interior", "Modern office interior with wooden slatted ceiling and glass meeting room"),
    ("commercial-exterior", "Commercial", "Commercial Exterior Solutions",
     "Commercial façades and exteriors that present your business with confidence, balancing presence, durability and function.",
     "/services#commercial-exterior", "Modern commercial building facade with wooden fins and glass storefront"),
]


def home():
    cards = "".join(f'''<a class="card reveal reveal-d{i % 4}" href="{href}">
      <div class="figure">{img(name, alt, "(max-width:620px) 100vw, (max-width:1080px) 50vw, 25vw")}</div>
      <div class="card__body"><span class="card__tag">{tagline}</span><h3 class="card__title">{title}</h3><p class="card__text">{text}</p><span class="card__more">Learn more {ARROW}</span></div>
    </a>''' for i, (name, tagline, title, text, href, alt) in enumerate(HOME_CARDS))

    body = f'''
<section class="hero" aria-label="Introduction">
  <div class="hero__media">{img("hero-villa", "Modern two-storey villa with white walls, teak wood soffits and tropical landscaping", eager=True, tag=False)}</div>
  <div class="container hero__inner">
    <span class="hero__kicker">Coimbatore &middot; Since 2004</span>
    <h1 class="display">Complete <span class="nowrap">A&ndash;Z</span> Interior &amp; Exterior Solutions</h1>
    <p class="hero__sub">Transform Your Space into a Haven of Style and Comfort.</p>
    <div class="hero__desc">
      <p>From residential homes to commercial establishments, VVON delivers comprehensive interior and exterior solutions tailored to your vision. With over 21 years of experience, we combine creative thinking, innovative designs and quality execution to bring every space to life.</p>
    </div>
    <div class="btn-row">
      <a class="btn btn--light" href="/get-a-quote">Get a Quote {ARROW}</a>
      <a class="btn btn--ghost-light" href="/services">Explore Our Services</a>
    </div>
  </div>
</section>

<section class="section statement" aria-labelledby="s-head">
  <div class="container">
    <span class="eyebrow reveal">Residential &amp; Commercial</span>
    <h2 class="h2 reveal" id="s-head">From first concept to final finish.</h2>
    <p class="lead reveal">Complete A&ndash;Z interior and exterior solutions for residential and commercial projects, planned, designed and executed by one experienced team.</p>
    <div class="btn-row center reveal"><a class="btn" href="/get-a-quote">Get a Quote</a></div>
    <div class="statement__media reveal">
      <div class="figure figure--wide">{img("front-elevation", "Front elevation of a modern residence with cantilevered slabs, wooden louvers and warm lighting", "100vw")}</div>
    </div>
  </div>
</section>

<section class="section--tight" aria-label="Company statistics">
  <div class="container">{STATS}</div>
</section>

<section class="section" aria-labelledby="about-head">
  <div class="container split split--5-7">
    <div class="reveal">
      <span class="eyebrow">About our company</span>
      <h2 class="h2" id="about-head">We Transform Spaces with Creativity, Innovation and Expertise.</h2>
    </div>
    <div class="prose reveal reveal-d1">
      <p>Since 2004, VVON has been transforming residential and commercial spaces through creative, innovative and functional design solutions.</p>
      <p>We understand that every space has a unique purpose and every client has a unique vision. We take pride in delivering comprehensive A&ndash;Z interior and exterior solutions, combining thoughtful design, quality workmanship and attention to detail.</p>
      <p>From homes to commercial establishments, we handle projects from concept to completion, creating spaces that bring together style, comfort and functionality.</p>
      <a class="link-arrow" href="/about-us">Read more about VVON {ARROW}</a>
    </div>
  </div>
</section>

<section class="section section--soft" aria-labelledby="svc-head">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">Our services</span><h2 class="h2" id="svc-head">Complete Interior &amp; Exterior Solutions for Every Space.</h2></div>
      <p class="muted">We provide end-to-end interior and exterior solutions for residential and commercial projects, transforming ideas into beautifully designed and functional spaces.</p>
    </div>
    <div class="cards cards--4">{cards}</div>
    <div class="offerings reveal">
      <span class="offerings__label">Specialised offerings:</span>
      <a class="chip" href="/services#modular-kitchen">Modular Kitchens</a>
      <a class="chip" href="/services#home-theater-setup">Home Theatre Setup</a>
      <a class="chip" href="/services#front-elevation">Front Elevation</a>
      <a class="chip" href="/services#civil-construction">Civil Construction</a>
      <a class="chip" href="/services#civil-engineering">Civil Engineering</a>
      <a class="chip" href="/services#special-projects">Special Projects</a>
    </div>
    <div class="btn-row center reveal" style="margin-top:36px"><a class="btn" href="/services">Explore Our Services {ARROW}</a></div>
  </div>
</section>

<section class="section" aria-labelledby="seg-head">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">Who we work with</span><h2 class="h2" id="seg-head">Homes and businesses, given equal care.</h2></div>
      <p class="muted">Whether it is a family home or a commercial establishment, we take the same complete, detail-led approach from concept to completion.</p>
    </div>
    <div class="segments">
      <article class="segment reveal">
        {img("residential-interior", "Warm contemporary living room interior", "(max-width:880px) 100vw, 50vw")}
        <div class="segment__body">
          <h3>Residential Projects</h3>
          <ul><li>Complete home interior solutions</li><li>Complete home exterior solutions</li><li>Functional, comfortable living spaces</li><li>Personalised designs</li><li>Creative home transformations</li></ul>
          <a class="btn btn--light" href="/get-a-quote">Discuss Your Project {ARROW}</a>
        </div>
      </article>
      <article class="segment reveal reveal-d1">
        {img("commercial-interior", "Bright modern commercial office interior", "(max-width:880px) 100vw, 50vw")}
        <div class="segment__body">
          <h3>Commercial Projects</h3>
          <ul><li>Commercial interior solutions</li><li>Commercial exterior solutions</li><li>Professional business environments</li><li>Functional commercial spaces</li><li>Customised to business requirements</li></ul>
          <a class="btn btn--light" href="/get-a-quote">Discuss Your Project {ARROW}</a>
        </div>
      </article>
    </div>
  </div>
</section>

{testimonials_section()}

{VALUES_BAND}

<section class="section" aria-labelledby="form-head" id="enquire">
  <div class="container split split--center">
    <div class="reveal">
      <span class="eyebrow">Enquiries</span>
      <h2 class="h2" id="form-head">Discuss Your Project With Us</h2>
      <p class="lead">Share a few details about your residential or commercial project and our team will get in touch.</p>
      <ul class="contact-list" style="margin-top:28px">
        <li><span class="ico">{icon("phone")}</span><div><h3>Phone</h3><a href="tel:{PHONE_HQ_TEL}">{PHONE_HQ}</a></div></li>
        <li><span class="ico">{icon("pin")}</span><div><h3>Head office</h3><p>Keeranatham Road, Coimbatore &ndash; 641035</p><a class="link-arrow" href="/get-a-quote#locations" style="font-size:.95rem;margin-top:6px">All our locations {ARROW}</a></div></li>
      </ul>
    </div>
    <div class="reveal reveal-d1">{enquiry_form("home", "home", "Submit")}</div>
  </div>
</section>
'''
    return page("/", "VVON | Interior & Exterior Solutions for Homes & Commercial Spaces",
                "VVON delivers complete A–Z residential and commercial interior and exterior solutions in Coimbatore. Established in 2004, with 21+ years of experience and 60 completed projects.",
                body, "/", overlay=True)


# ---------------------------------------------------------------- SERVICES
SERVICES = [
    ("interior-designing", "Interior Designing", "residential-interior",
     "Contemporary home interior with walnut TV wall, false ceiling and natural light",
     ["We create thoughtfully designed residential and commercial interiors that combine aesthetics, comfort and functionality.",
      "From living rooms, bedrooms and wardrobes to offices and showrooms, we plan every element around how the space will be used, then guide you through each stage from concept to the final finishing touches."],
     ["Residential", "Commercial"]),
    ("exterior-designing", "Exterior Designing", "building-exterior",
     "White modern building exterior with wooden window screens against a blue sky",
     ["We develop creative exterior design solutions that enhance the appearance, usability and character of residential and commercial properties.",
      "Our exterior work includes sit-outs, outdoor living areas, landscaping and façade treatments that complement the building and suit everyday use."],
     ["Residential", "Commercial"]),
    ("front-elevation", "Front Elevation", "front-elevation",
     "Front elevation of a modern residence with wooden louvers, stone cladding and glass balcony",
     ["We design distinctive building elevations that reflect architectural creativity, functionality and individual preferences.",
      "We understand that the front elevation creates the first impression, so we balance proportion, materials and detailing to give every building a façade with lasting appeal."],
     ["Residential", "Commercial"]),
    ("civil-construction", "Civil Construction", "civil-construction",
     "Residential building under construction with concrete frame, brickwork and scaffolding",
     ["We provide construction solutions with a focus on quality workmanship, practical planning and reliable execution.",
      "From the structure to the finishing stages, our team coordinates every step so that design intent, quality and timelines are maintained throughout the project."],
     ["Residential", "Commercial"]),
    ("special-projects", "Special Projects", "wood-entryway",
     "Custom wooden entryway unit with built-in seating, shelving and concealed lighting",
     ["We take on customised residential and commercial projects, delivering creative solutions based on individual requirements.",
      "Whether it is a renovation, a redesign or a one-of-a-kind feature, we take your ideas and turn them into well-crafted spaces tailored to your taste."],
     ["Residential", "Commercial"]),
    ("civil-engineering", "Civil Engineering", "commercial-exterior",
     "Modern multi-storey commercial building with glass storefront",
     ["We combine engineering expertise and practical planning to deliver functional and well-executed building solutions.",
      "Our engineering input ensures that every space we design is structurally sound, practical to build and suited to its long-term use."],
     ["Residential", "Commercial"]),
    ("home-theater-setup", "Home Theater Setup", "home-theater",
     "Private home theatre with tiered recliner seating, acoustic wall panels and projection screen",
     ["We create customised home entertainment environments with thoughtful interior planning, comfort and functional design.",
      "From seating layout and acoustic treatment to lighting and finishes, we design home theatres that deliver an immersive experience and fit seamlessly into your home."],
     ["Residential"]),
    ("modular-kitchen", "Modular Kitchen", "modular-kitchen",
     "L-shaped modular kitchen with sage-grey cabinets, quartz countertop and tall pantry unit",
     ["We design practical and stylish modular kitchens tailored to available space, storage requirements and customer preferences.",
      "Each module is customisable, from cabinet layouts and finishes to countertops and appliances, so your kitchen works efficiently and looks the way you want."],
     ["Residential", "Commercial"]),
]


# The 8 A–Z solution categories lead the Services page. The original 8 services
# (SERVICES above) are kept as "specialised offerings" with their original anchors.
CATEGORIES = [
    ("residential-interior", "Residential Interior Solutions", "residential-interior",
     "Contemporary home interior with walnut panelling, dining area and warm lighting",
     ["We design and execute complete home interiors that are comfortable, functional and personal to the way you live.",
      "From living rooms, bedrooms and wardrobes to kitchens and entertainment spaces, we plan every room around your lifestyle and guide the work from concept to the final finishing touches."],
     "Residential", ["interior-designing", "modular-kitchen", "home-theater-setup"]),
    ("residential-exterior", "Residential Exterior Solutions", "front-elevation",
     "Modern residence front elevation with wooden louvers and stone cladding at dusk",
     ["We create home exteriors that combine curb appeal with everyday practicality.",
      "Our residential exterior work covers front elevations, sit-outs, outdoor living areas and landscaping, designed to complement the architecture of your home and suit daily use."],
     "Residential", ["exterior-designing", "front-elevation"]),
    ("commercial-interior", "Commercial Interior Solutions", "commercial-interior",
     "Modern office interior with wooden slatted ceiling and glass meeting room",
     ["We deliver professional interiors for offices, showrooms, retail outlets and other commercial establishments.",
      "We plan each space around how your team works and how your customers move through it, creating functional business environments that reflect your brand."],
     "Commercial", ["interior-designing", "special-projects"]),
    ("commercial-exterior", "Commercial Exterior Solutions", "commercial-exterior",
     "Modern commercial building facade with wooden fins and glass storefront",
     ["We design commercial façades and exteriors that present your business with confidence.",
      "Our commercial exterior solutions balance visual presence, durability and function, giving your premises a professional first impression."],
     "Commercial", ["exterior-designing", "front-elevation"]),
    ("complete-home", "Complete Home Interior &amp; Exterior Works", "hero-villa",
     "Modern two-storey villa with white walls, teak wood soffits and tropical landscaping",
     ["We take complete responsibility for your home, inside and out, from planning and construction to interiors and exteriors.",
      "With one experienced team managing every stage, your home is designed and executed as a single, coordinated project, with consistent quality and attention to detail throughout."],
     "Residential", ["civil-construction", "civil-engineering", "interior-designing", "exterior-designing"]),
    ("complete-commercial", "Complete Commercial Interior &amp; Exterior Works", "building-exterior",
     "White modern building exterior with wooden window screens against a blue sky",
     ["We handle complete commercial projects, bringing construction, interiors and exteriors together under one team.",
      "We plan each project around your business requirements and coordinate every stage so that design intent, quality and timelines are maintained from start to finish."],
     "Commercial", ["civil-construction", "civil-engineering", "interior-designing", "exterior-designing"]),
    ("space-planning", "Space Planning and Design", "bedroom",
     "Serene bedroom interior with natural textures and garden view",
     ["We plan spaces that work as well as they look.",
      "Through careful space planning, we organise layouts, circulation, storage and lighting so that every residential and commercial space makes the best use of the available area."],
     "Residential &amp; Commercial", ["interior-designing", "civil-engineering"]),
    ("customised-solutions", "Customised Design and Execution Solutions", "wood-entryway",
     "Custom wooden entryway unit with built-in seating, shelving and concealed lighting",
     ["We take on customised projects for clients who need a solution designed specifically for them.",
      "Whether it is a renovation, a redesign or a one-of-a-kind feature, we take your ideas and turn them into well-crafted spaces tailored to your requirements."],
     "Residential &amp; Commercial", ["special-projects"]),
]

OFFERING_TITLES = {sid: title for sid, title, *_ in SERVICES}


def services():
    index = "".join(f'<a class="chip" href="#{cid}">{title}</a>' for cid, title, *_ in CATEGORIES)
    items = "".join(f'''<article class="svc" id="{cid}">
      <div class="svc__media reveal"><div class="figure figure--32">{img(name, alt, "(max-width:820px) 100vw, 50vw")}</div></div>
      <div class="reveal reveal-d1">
        <span class="svc__num">{i + 1:02d} &middot; {seg}</span>
        <h2>{title}</h2>
        {"".join(f"<p>{p}</p>" for p in paras)}
        <div class="svc__meta"><span class="svc__includes">Includes:</span>{"".join(f'<a class="chip" href="#{o}">{OFFERING_TITLES[o]}</a>' for o in offers)}</div>
        <div class="btn-row"><a class="btn" href="/get-a-quote">Get a Quote {ARROW}</a></div>
      </div>
    </article>''' for i, (cid, title, name, alt, paras, seg, offers) in enumerate(CATEGORIES))

    offerings = "".join(f'''<article class="card offering reveal reveal-d{i % 4}" id="{sid}">
      <div class="card__body"><span class="card__tag">{" &middot; ".join(segs)}</span><h3 class="card__title">{title}</h3>
      {"".join(f'<p class="card__text">{p}</p>' for p in paras)}</div>
    </article>''' for i, (sid, title, name, alt, paras, segs) in enumerate(SERVICES))

    body = f'''
<section class="page-hero page-hero--sky">
  <div class="container">
    <span class="eyebrow reveal">Our services</span>
    <h1 class="display reveal">Complete Interior &amp; Exterior Solutions for Every Space.</h1>
    <p class="lead reveal">We provide end-to-end interior and exterior solutions for residential and commercial projects, transforming ideas into beautifully designed and functional spaces.</p>
    <nav class="svc-index reveal" aria-label="Services on this page">{index}</nav>
  </div>
</section>

<section class="section" aria-label="Interior and exterior solutions">
  <div class="container svc-list">{items}</div>
</section>

<section class="section section--soft" aria-labelledby="off-head">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">Specialised offerings</span><h2 class="h2" id="off-head">Specialised Works Within Our A&ndash;Z Solutions.</h2></div>
      <p class="muted">Our interior and exterior solutions bring together the specialised works each project needs. These offerings are available as part of a complete project or individually.</p>
    </div>
    <div class="cards cards--4">{offerings}</div>
  </div>
</section>

<section class="section--tight">
  <div class="container">
    <div class="band reveal">
      <span class="eyebrow" style="color:rgba(255,255,255,.6)">Start a project</span>
      <h2 class="h2">Have a Residential or Commercial Project in Mind?</h2>
      <p class="lead measure">Tell us about your space and requirements. We will help you plan the right combination of design and execution, from a single room to a complete building.</p>
      <div class="btn-row"><a class="btn btn--light" href="/get-a-quote">Discuss Your Project {ARROW}</a><a class="btn btn--ghost-light" href="/get-a-quote#contact">Contact Our Team</a></div>
    </div>
  </div>
</section>
'''
    return page("/services", "Residential & Commercial Interior & Exterior Solutions | VVON",
                "Complete A–Z interior and exterior solutions from VVON for residential and commercial projects: complete home and commercial works, space planning and customised design and execution.",
                body, "/services", og_image="residential-interior")


# ---------------------------------------------------------------- ABOUT
APPROACH = ["Understanding client requirements", "Creative and innovative design concepts", "Functional space planning",
            "Quality materials and workmanship", "Attention to detail", "Professional project execution", "Customer satisfaction"]


def about():
    steps = "".join(f"<li><span>{s}</span></li>" for s in APPROACH)
    steps += (f'<li class="steps__cta"><span>Ready to start? Let&rsquo;s plan your space together.</span>'
              f'<a class="link-arrow" href="/get-a-quote">Discuss Your Project {ARROW}</a></li>')
    body = f'''
<section class="page-hero page-hero--sky">
  <div class="container split split--7-5" style="align-items:end">
    <div>
      <span class="eyebrow reveal">About us</span>
      <h1 class="display reveal">We Build Spaces That Inspire.</h1>
    </div>
    <p class="lead reveal reveal-d1" style="margin-bottom:.6em">Complete A&ndash;Z interior &amp; exterior solutions for residential and commercial projects, since 2004.</p>
  </div>
  <div class="container page-hero__media reveal">
    <div class="figure figure--wide">{img("wood-entryway", "Custom wooden entryway joinery with built-in seat, shelving and warm lighting", "100vw", eager=True)}</div>
  </div>
</section>

<section class="section" aria-labelledby="intro-head">
  <div class="container split split--5-7">
    <div class="reveal"><span class="eyebrow">Who we are</span><h2 class="h2" id="intro-head">Established 2004. Built on experience.</h2></div>
    <div class="prose reveal reveal-d1">
      <p>VVON is a professional interior and exterior solutions company established in 2004, delivering comprehensive design and execution services for residential and commercial projects.</p>
      <p>With over 21 years of experience and 60 successfully completed projects, we understand the importance of combining aesthetics, functionality and quality in every project.</p>
      <p>We take pride in understanding our clients' requirements and transforming their ideas into thoughtfully designed spaces.</p>
      <p>Our approach focuses on creativity, innovation, attention to detail and customer satisfaction.</p>
    </div>
  </div>
  <div class="container" style="margin-top:clamp(48px,6vw,80px)">{STATS}</div>
</section>

<section class="section section--soft" aria-label="Vision and mission">
  <div class="container vm">
    <div class="vm__item reveal"><span class="eyebrow">Our vision</span><h3>A trusted name in interior &amp; exterior solutions</h3><p>To become a trusted name in residential and commercial interior and exterior solutions by creating innovative, functional and inspiring spaces.</p></div>
    <div class="vm__item reveal reveal-d1" style="background:#e9f1f9"><span class="eyebrow">Our mission</span><h3>Bringing every vision to life</h3><p>To deliver comprehensive A&ndash;Z interior and exterior solutions through creative designs, quality workmanship and reliable project execution while ensuring every client's vision becomes a reality.</p></div>
  </div>
</section>

<section class="section" aria-labelledby="ap-head">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">Our approach</span><h2 class="h2" id="ap-head">How we work, on every project.</h2></div>
      <div class="figure figure--32" style="width:min(420px,100%)">{img("bedroom", "Serene bedroom interior with natural textures and garden view", "420px")}</div>
    </div>
    <ol class="steps reveal">{steps}</ol>
  </div>
</section>

{testimonials_section()}

{VALUES_BAND}
'''
    return page("/about-us", "About VVON | Interior & Exterior Solutions Since 2004",
                "Established in 2004, VVON delivers complete A–Z interior and exterior solutions for residential and commercial projects, with 21+ years of experience and 60 projects completed.",
                body, "/about-us", og_image="wood-entryway")


# ---------------------------------------------------------------- GET A QUOTE
def quote():
    body = f'''
<section class="page-hero page-hero--sky" style="padding-bottom:0">
  <div class="container">
    <span class="eyebrow reveal">Get a quote</span>
    <h1 class="display reveal">Request a Quote for Your Next Project</h1>
    <p class="lead reveal">Tell us about your residential or commercial project, and our team will get back to you shortly.</p>
  </div>
</section>

<section class="section" style="padding-top:clamp(40px,5vw,64px)">
  <div class="container split split--7-5">
    <div class="reveal">{enquiry_form("quote", "quote", "Get a Quote", last_name=True)}</div>
    <aside class="reveal reveal-d1" id="contact" aria-labelledby="contact-head" style="scroll-margin-top:100px">
      <span class="eyebrow">Contact our team</span>
      <h2 class="h3" id="contact-head" style="font-size:1.6rem">For enquiries about residential or commercial projects:</h2>
      <ul class="contact-list" style="margin-top:26px">
        <li><span class="ico">{icon("pin")}</span><div><h3>Head office</h3><p>Keeranatham Road, Coimbatore &ndash; 641035</p><a class="link-arrow" href="#locations" style="font-size:.95rem;margin-top:6px">All our locations {ARROW}</a></div></li>
        <li><span class="ico">{icon("clock")}</span><div><h3>Office hours</h3><p>Monday &ndash; Friday: 9AM &ndash; 6PM</p></div></li>
        <li><span class="ico">{icon("mail")}</span><div><h3>Email</h3><a href="mailto:{EMAIL}">{EMAIL}</a></div></li>
        <li><span class="ico">{icon("phone")}</span><div><h3>Phone</h3><a href="tel:{PHONE_QUOTE_TEL}">{PHONE_QUOTE}</a></div></li>
      </ul>
      <div class="figure figure--32" style="margin-top:32px">{img("building-exterior", "White modern building exterior with wooden window screens", "(max-width:880px) 100vw, 40vw")}</div>
    </aside>
  </div>
</section>

<section class="section section--soft" id="locations" aria-labelledby="loc-head" style="scroll-margin-top:80px">
  <div class="container">
    <div class="section-head reveal">
      <div><span class="eyebrow">Our locations</span><h2 class="h2" id="loc-head">Where to Find Us</h2></div>
      <p class="muted">Our locations in Coimbatore. For project enquiries, please contact our team by phone or email.</p>
    </div>
    <div class="locations locations--{len(LOCATIONS)}">
      {"".join(f'<article class="location reveal reveal-d{i}" id="loc-{key}"><span class="ico">{icon("pin")}</span><h3>{heading}</h3>{address_html(name, lines)}</article>' for i, (key, heading, name, lines) in enumerate(LOCATIONS))}
    </div>
  </div>
</section>
'''
    return page("/get-a-quote", "Get a Quote | VVON Interior & Exterior Solutions, Coimbatore",
                "Discuss your residential or commercial interior and exterior project with VVON. Share your requirements and our team will get back to you shortly.",
                body, "/get-a-quote", og_image="building-exterior")


# ---------------------------------------------------------------- BLOG
POSTS = [
    {
        "slug": "transform-your-living-space-5-effortless-diy-projects-for-a-living-room-makeover",
        "title": "Transform Your Living Space: 5 Effortless DIY Projects for a Living Room Makeover",
        "excerpt": "Are you tired of looking at the same old living room? A few creative DIY projects can breathe new life into your space without straining...",
        "date": "2025-07-16", "date_h": "Jul 16, 2025", "read": "4 min read",
        "cover": "blog-gallery-wall", "cover_alt": "Gallery wall with a mix of framed art pieces",
        "src": "post1.html",
    },
    {
        "slug": "sustainable-interior-design-a-complete-guide-for-eco-friendly-living-in-2025",
        "title": "Sustainable Interior Design: A Complete Guide for Eco-Friendly Living in 2025",
        "excerpt": "In today’s environmentally conscious world, sustainable interior design is more than just a trend—it’s a movement toward responsible...",
        "date": "2025-07-11", "date_h": "Jul 11, 2025", "read": "2 min read",
        "cover": "bedroom", "cover_alt": "Bedroom with natural materials, indoor plants and daylight",
        "src": "post2.html",
    },
]

POST_CTA = ("Looking to transform your residential or commercial space? Contact VVON for complete A–Z interior and exterior solutions.")


def post_cards():
    return "".join(f'''<a class="card post-card reveal reveal-d{i}" href="/post/{p["slug"]}">
      <div class="figure">{img(p["cover"], p["cover_alt"], "(max-width:760px) 100vw, 50vw", tag=False)}</div>
      <div class="card__body">
        <div class="post-meta"><span>VVON Team</span><span><time datetime="{p["date"]}">{p["date_h"]}</time></span><span>{p["read"]}</span></div>
        <h2 class="card__title" style="font-size:1.45rem">{esc(p["title"])}</h2>
        <p class="card__text">{esc(p["excerpt"])}</p>
        <span class="card__more">Read article {ARROW}</span>
      </div>
    </a>''' for i, p in enumerate(POSTS))


def blog(path, title):
    body = f'''
<section class="page-hero page-hero--sky">
  <div class="container">
    <span class="eyebrow reveal">Blogs</span>
    <h1 class="display reveal">Ideas &amp; insights for better spaces.</h1>
    <p class="lead reveal">Design ideas, guides and insights from VVON on residential and commercial interior and exterior spaces.</p>
  </div>
</section>
<section class="section" style="padding-top:clamp(32px,4vw,56px)" aria-label="All posts">
  <div class="container"><div class="posts">{post_cards()}</div></div>
</section>
'''
    return page(path, title,
                "Design ideas, guides and insights from VVON on residential and commercial interior and exterior spaces.",
                body, "/blog", og_image="blog-gallery-wall", canonical=SITE + "/blog")


def blank_redirect():
    """/blank duplicated /blog on the Wix site. Keep the URL alive and send visitors (and search engines) to /blog.
    Hosting-level 301 rules are also provided in _redirects, vercel.json and .htaccess."""
    return f'''<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<title>Blogs | VVON</title>
<meta name="robots" content="noindex,follow">
<link rel="canonical" href="{SITE}/blog">
<meta http-equiv="refresh" content="0; url=/blog">
<script>location.replace("/blog");</script>
</head>
<body><p>This page has moved to <a href="/blog">VVON Blogs</a>.</p></body>
</html>
'''


def transform_post(raw, kind):
    h = raw.strip()
    # Swap the Wix-hosted image for the local optimised copy.
    h = re.sub(r'<img src="[^"]*322de4_ee48ae53a4d34b80a3305821bf6b9b48[^"]*" alt="([^"]*)">\s*<figcaption>(.*?)</figcaption>',
               lambda m: f'<figure><div class="figure">{img("blog-gallery-wall", html.unescape(m.group(1)), "(max-width:760px) 100vw, 760px", tag=False)}</div><figcaption>{m.group(2)}</figcaption></figure>',
               h, flags=re.S)
    if kind == "post2":
        h = re.sub(r"<h3>(.*?)</h3>", r"<h2>\1</h2>", h)
        h = re.sub(r"<h5>(.*?)</h5>", r"<h3>\1</h3>", h)
        # Remove the old closing CTA (replaced by the shared brand CTA block).
        h = re.sub(r"<h2>Ready to create a sustainable and stylish home\?.*?</h2>\s*$", "", h, flags=re.S)
    else:
        h = re.sub(r"<p>Take the first step towards your dream home\..*?</p>\s*$", "", h, flags=re.S)
    return h.strip()


def post(p):
    raw = open(os.path.join(ROOT, "content", p["src"]), encoding="utf-8").read()
    content = transform_post(raw, p["src"].split(".")[0])
    url = f"{SITE}/post/{p['slug']}"
    ld = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
        "datePublished": p["date"], "author": {"@type": "Organization", "name": SITE_NAME},
        "publisher": {"@id": f"{SITE}/#business"}, "mainEntityOfPage": url,
        "image": f"{SITE}/assets/img/{p['cover']}-1600.webp",
    }
    others = [o for o in POSTS if o is not p]
    more = "".join(f'<li><a class="link-arrow" href="/post/{o["slug"]}">{esc(o["title"])} {ARROW}</a></li>' for o in others)
    body = f'''
<article class="section" style="padding-top:clamp(40px,6vw,80px)">
  <div class="container">
    <div class="article">
      <a class="back-link" href="/blog">&larr; All posts</a>
      <div class="post-meta"><span>VVON Team</span><span><time datetime="{p["date"]}">{p["date_h"]}</time></span><span>{p["read"]}</span></div>
      <h1>{esc(p["title"])}</h1>
      <div class="article-body">{content}</div>
      <div class="article-cta">
        <p>{esc(POST_CTA)}</p>
        <div class="btn-row"><a class="btn" href="/get-a-quote">Get a Quote {ARROW}</a><a class="btn btn--ghost" href="/services">Explore Our Services</a></div>
      </div>
      <div style="margin-top:48px"><span class="eyebrow">Recent posts</span><ul style="list-style:none;padding:0;margin:0">{more}</ul></div>
    </div>
  </div>
</article>
'''
    desc = re.sub(r"<[^>]+>", "", content).strip().split("\n")[0][:155].rsplit(" ", 1)[0] + "…"
    return page(f"/post/{p['slug']}", p["title"], desc, body, "/blog", og_image=p["cover"], extra_ld=ld)


def notfound():
    body = f'''<section class="section notfound"><div class="container">
  <span class="eyebrow">404</span><h1 class="h2">This page could not be found.</h1>
  <p class="lead">The link may be outdated. Explore our services or get in touch with our team.</p>
  <div class="btn-row center" style="margin-top:24px"><a class="btn" href="/">Back to home</a><a class="btn btn--ghost" href="/services">Explore Our Services</a></div>
</div></section>'''
    return page("/404", "Page not found | VVON", "The page you are looking for could not be found.", body, "", robots="noindex,follow")


def write(rel, content):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("wrote", rel)


def sitemap():
    urls = ["", "/services", "/about-us", "/get-a-quote", "/blog"] + [f"/post/{p['slug']}" for p in POSTS]
    items = "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{items}</urlset>\n'


# Deploy output. Only public site files are copied into dist/, so build.py,
# content/, _source-images/ and project notes are never published.
DIST = os.path.join(ROOT, "dist")
PUBLIC_FILES = ["index.html", "404.html", "robots.txt", "sitemap.xml"]
PUBLIC_DIRS = ["assets", "services", "about-us", "get-a-quote", "blog", "blank", "post"]


def export_dist():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    for rel in PUBLIC_FILES:
        shutil.copy2(os.path.join(ROOT, rel), os.path.join(DIST, rel))
    for rel in PUBLIC_DIRS:
        shutil.copytree(os.path.join(ROOT, rel), os.path.join(DIST, rel))
    count = sum(len(files) for _, _, files in os.walk(DIST))
    print(f"exported {count} files to dist/")


if __name__ == "__main__":
    write("index.html", home())
    write("services/index.html", services())
    write("about-us/index.html", about())
    write("get-a-quote/index.html", quote())
    write("blog/index.html", blog("/blog", "Blog | VVON Interior & Exterior Design Ideas"))
    write("blank/index.html", blank_redirect())
    for p in POSTS:
        write(f"post/{p['slug']}/index.html", post(p))
    write("404.html", notfound())
    write("sitemap.xml", sitemap())
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    if "--no-dist" not in sys.argv:
        export_dist()
