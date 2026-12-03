"""Build the public Pages artifact from the static site and due manuscripts."""

from datetime import date, datetime, time
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET

SITE_URL = "https://roamlypet.com"
ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
now = datetime.now(ZoneInfo("Asia/Shanghai"))
output = Path(sys.argv[1]).resolve()
output.mkdir()
for item in ROOT.iterdir():
    if item.name.startswith(".") and item.name != ".nojekyll":
        continue
    if item.name in {"article-queue", "scripts", "CNAME"} or item == output:
        continue
    if item.is_dir():
        shutil.copytree(item, output / item.name)
    else:
        shutil.copy2(item, output / item.name)

days = set()
slugs = set()
articles = []
for path in sorted((ROOT / "article-queue").glob("*.json")):
    article = json.loads(path.read_text(encoding="utf-8-sig"))
    day = date.fromisoformat(article["publish_on"])
    slug = article["slug"]
    if day.weekday() != 2 or day in days:
        raise ValueError(f"{path.name}: supply a unique Wednesday publish_on date")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in slugs or (ROOT / slug).exists():
        raise ValueError(f"{path.name}: slug must be unique and URL-safe")
    for key in ("title", "description"):
        if not isinstance(article[key], str) or not article[key].strip():
            raise ValueError(f"{path.name}: {key} must be nonempty text")
    paragraphs = article["paragraphs"]
    if not isinstance(paragraphs, list) or not paragraphs or any(not isinstance(p, str) or not p.strip() for p in paragraphs):
        raise ValueError(f"{path.name}: paragraphs must be a nonempty list of text")
    days.add(day)
    slugs.add(slug)
    if datetime.combine(day, time(10), now.tzinfo) <= now:
        articles.append((day, article))

if articles:
    listing = output / "blog/index.html"
    template = listing.read_text(encoding="utf-8")
    sitemap = output / "sitemap.xml"
    ET.register_namespace("", NS)
    tree = ET.parse(sitemap)
    cards = []
    for day, article in sorted(articles, reverse=True):
        slug = article["slug"]
        title = escape(article["title"])
        description = escape(article["description"])
        published = day.isoformat()
        url = f"{SITE_URL}/{slug}/"
        body = "".join(f"<p>{escape(p)}</p>" for p in article["paragraphs"])
        main = f'<main id="main" class="site-main"><article style="max-width:760px;margin:2rem auto;padding:0 1rem"><h1>{title}</h1><p><time datetime="{published}">{published}</time></p>{body}<p><a href="../blog/">All Memorial Guides</a></p></article></main>'
        html, count = re.subn(r"<main\b[^>]*>.*?</main>", lambda _: main, template, count=1, flags=re.S)
        if count != 1:
            raise ValueError("Memorial Guides template is missing its main element")
        html = re.sub(r"<script\b[^>]*type=\"application/ld\+json\"[^>]*>.*?</script>", "", html, flags=re.S)
        html = re.sub(r'<meta\b[^>]*(?:name="(?:description|twitter:[^"]+)"|property="(?:og|article):[^"]+")[^>]*>', "", html)
        html = re.sub(r'<link\b[^>]*rel="(?:canonical|next|prev)"[^>]*>', "", html)
        head = f'<title>{title} | Roamly Pet</title><meta name="description" content="{description}"><link rel="canonical" href="{url}">'
        html = re.sub(r"<title>.*?</title>", lambda _: head, html, count=1, flags=re.S)
        (output / slug).mkdir()
        (output / slug / "index.html").write_text(html, encoding="utf-8")
        cards.append((slug, title, description))
        entry = ET.SubElement(tree.getroot(), f"{{{NS}}}url")
        ET.SubElement(entry, f"{{{NS}}}loc").text = url
        ET.SubElement(entry, f"{{{NS}}}lastmod").text = published

    for path, prefix in (("blog/index.html", "../"), ("category/pet-memorial-guides/index.html", "../../")):
        archive = output / path
        html = archive.read_text(encoding="utf-8")
        listing_html = "".join(f'<article class="ast-grid-common-col ast-article-post"><h2><a href="{prefix}{slug}/">{title}</a></h2><p>{description}</p></article>' for slug, title, description in cards)
        html, count = re.subn(r"<main\b[^>]*>", lambda match: match[0] + listing_html, html, count=1)
        if count != 1:
            raise ValueError(f"Missing archive main element in {path}")
        archive.write_text(html, encoding="utf-8")
    tree.write(sitemap, encoding="utf-8", xml_declaration=True)

print(f"Pages artifact includes {len(articles)} scheduled articles")
