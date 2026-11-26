#!/usr/bin/env python3
"""Doda SEO oznake (canonical, opis, Open Graph, Twitter, JSON-LD) v strani Sidebit.

Uporaba: python3 seo_head.py
Skripta je idempotentna: blok med <!-- SEO:start --> in <!-- SEO:end --> ob
vsakem zagonu ustvari na novo. Strani, ki že imajo svoj canonical (ročno urejen
SEO), pusti pri miru. Po zagonu poženi še generate_sitemap.py.
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

SITE = "https://sidebit.si"
LOGO = SITE + "/" + quote("sidebit-logo-pastel(1).png")
ROOT = Path(__file__).resolve().parent
START, END = "<!-- SEO:start -->", "<!-- SEO:end -->"
BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\s*", re.S)
TAIL = "Brezplačno spletno orodje v slovenščini, brez registracije."

EDU = re.compile(
    r"kemij|fizik|biolog|matemat|enačb|cikel|glikoliz|dihanj|glukoz|snovi|"
    r"trener|kviz|kartic|učn|ucn|ocen|sklon|glagol|angleš|nihanj|valovanj|"
    r"energij|dinamik|termodinam|toplot|elektri|upor|trki|met|vrenj|fazne|"
    r"raztopin|kislin|redoks|spojin|matrik|ulomk|pitagor|grafov|statistik|"
    r"verjetnost|kombinatorik|geometri|izrek|ploščin|gostot|viskoznost|"
    r"razpolovni|vaje|laboratorij",
    re.I,
)


def text_of(fragment):
    fragment = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S | re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def first(pattern, source):
    m = re.search(pattern, source, re.S | re.I)
    return text_of(m.group(1)) if m else ""


def shorten(text, limit=158):
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:–-")
    return cut + "…"


def build_description(page):
    lead = first(r"<header\b[^>]*>.*?<p\b[^>]*>(.*?)</p>", page)
    if not lead:
        lead = first(r"<main\b[^>]*>.*?<p\b[^>]*>(.*?)</p>", page)
    lead = lead.strip()
    if lead and not lead.endswith((".", "!", "?")):
        lead += "."
    desc = f"{lead} {TAIL}".strip() if len(lead) < 110 else lead
    return shorten(desc)


def fix_title(title):
    title = re.sub(r"\s*[–—-]\s*Sidebit\s*\|\s*Sidebit$", " | Sidebit", title)
    title = re.sub(r"\s*[–—-]\s*Sidebit$", " | Sidebit", title)
    if "sidebit" not in title.lower():
        title += " | Sidebit"
    return title


def esc(value):
    return html.escape(value, quote=True)


def ld_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")


def tool_block(url, title, name, desc, category):
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "@id": url + "#orodje",
                "name": name,
                "url": url,
                "description": desc,
                "applicationCategory": category,
                "operatingSystem": "Vsi sistemi s sodobnim spletnim brskalnikom",
                "inLanguage": "sl",
                "isAccessibleForFree": True,
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
                "publisher": {"@id": SITE + "/#organizacija"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Sidebit", "item": SITE + "/"},
                    {"@type": "ListItem", "position": 2, "name": name, "item": url},
                ],
            },
        ],
    }
    return common_meta(url, title, desc) + (
        f'<script type="application/ld+json">\n{ld_json(graph)}\n</script>\n'
    )


def common_meta(url, title, desc):
    return (
        f'<link rel="canonical" href="{esc(url)}">\n'
        '<meta name="robots" content="index, follow, max-image-preview:large">\n'
        '<meta property="og:type" content="website">\n'
        '<meta property="og:locale" content="sl_SI">\n'
        '<meta property="og:site_name" content="Sidebit">\n'
        f'<meta property="og:title" content="{esc(title)}">\n'
        f'<meta property="og:description" content="{esc(desc)}">\n'
        f'<meta property="og:url" content="{esc(url)}">\n'
        f'<meta property="og:image" content="{esc(LOGO)}">\n'
        '<meta name="twitter:card" content="summary">\n'
        f'<meta name="twitter:title" content="{esc(title)}">\n'
        f'<meta name="twitter:description" content="{esc(desc)}">\n'
        '<meta name="theme-color" content="#fffbf2">\n'
    )


def index_block(title, desc):
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": SITE + "/#organizacija",
                "name": "Sidebit",
                "url": SITE + "/",
                "logo": LOGO,
            },
            {
                "@type": "WebSite",
                "@id": SITE + "/#spletisce",
                "name": "Sidebit",
                "url": SITE + "/",
                "description": desc,
                "inLanguage": "sl",
                "publisher": {"@id": SITE + "/#organizacija"},
            },
        ],
    }
    return common_meta(SITE + "/", title, desc) + (
        f'<script type="application/ld+json">\n{ld_json(graph)}\n</script>\n'
    )


def inject(page, block, title, desc):
    page = BLOCK_RE.sub("", page)
    page = re.sub(r"<title>.*?</title>", lambda _: f"<title>{esc(title)}</title>", page, count=1, flags=re.S | re.I)
    if desc:
        page = re.sub(r"<title>.*?</title>",
                      lambda m: m.group(0) + f'\n<meta name="description" content="{esc(desc)}">',
                      page, count=1, flags=re.S | re.I)
    return re.sub(r"</head\s*>", lambda m: f"{START}\n{block}{END}\n{m.group(0)}", page, count=1, flags=re.I)


def main():
    changed = 0
    for path in sorted((ROOT / "orodja").glob("*.html")):
        page = path.read_text(encoding="utf-8-sig")
        head = re.split(r"</head\s*>", BLOCK_RE.sub("", page), maxsplit=1, flags=re.I)[0]
        if re.search(r'rel=["\']?canonical', head, re.I):
            continue  # ročno urejen SEO
        title = fix_title(text_of(first(r"<title>(.*?)</title>", head)) or first(r"<h1\b[^>]*>(.*?)</h1>", page))
        name = first(r"<h1\b[^>]*>(.*?)</h1>", page) or title.split(" | ")[0]
        has_desc = re.search(r'<meta\b[^>]*name=["\']description["\']', head, re.I)
        if has_desc:
            m = re.search(r'<meta\b[^>]*name=["\']description["\'][^>]*content=["\']([^"\']*)', head, re.I) or \
                re.search(r'<meta\b[^>]*content=["\']([^"\']*)["\'][^>]*name=["\']description', head, re.I)
            desc = html.unescape(m.group(1)) if m else build_description(page)
        else:
            desc = build_description(page)
        url = SITE + "/orodja/" + quote(path.name)
        category = "EducationalApplication" if EDU.search(path.stem + " " + name) else "UtilitiesApplication"
        new = inject(page, tool_block(url, title, name, desc, category), title, None if has_desc else desc)
        if new != page:
            path.write_text(new, encoding="utf-8")
            changed += 1

    index = ROOT / "index.html"
    page = index.read_text(encoding="utf-8-sig")
    head = re.split(r"</head\s*>", page, maxsplit=1, flags=re.I)[0]
    title = text_of(first(r"<title>(.*?)</title>", head))
    m = re.search(r'<meta content="([^"]*)" name="description"', head) or \
        re.search(r'<meta name="description" content="([^"]*)"', head)
    desc = html.unescape(m.group(1))
    new = inject(page, index_block(title, desc), title, None)
    if new != page:
        index.write_text(new, encoding="utf-8")
        changed += 1
    print(f"Posodobljenih datotek: {changed}")


if __name__ == "__main__":
    main()
