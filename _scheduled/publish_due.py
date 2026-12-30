# -*- coding: utf-8 -*-
# Runs in GitHub Actions from the repo root (see .github/workflows/publish-scheduled-posts.yml).
# Publishes any queued post whose publish_date has arrived: moves it from _scheduled/ into Blog/
# and inserts its sitemap.xml <url> and Blog/index.html card. Idempotent — a post already in
# Blog/ is skipped and its queue copy cleaned up, so re-runs never double-publish.
#
# Local testing: set PUBLISH_TODAY=YYYY-MM-DD to simulate a date; add --dry-run to only list.
import os, sys, io, json, datetime, re

DRY = "--dry-run" in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHED = os.path.join(ROOT, "_scheduled")
BASE = "https://www.sheabusinesssolutions.com"

def read(p): return io.open(p, encoding="utf-8", newline="").read()
def write(p, t): io.open(p, "w", encoding="utf-8", newline="").write(t)
def nl_of(t): return "\r\n" if "\r\n" in t else "\n"

def public_path(meta):
    return "/Blog/" + meta["slug"].removesuffix(".html")

def unique_fields(pairs):
    node = dict(pairs)
    if len(node) != len(pairs):
        raise ValueError("Duplicate structured data property")
    return node

def schema_nodes(raw):
    doc = json.loads(raw, object_pairs_hook=unique_fields)
    return doc.get('@graph', [doc])

def node_types(node):
    types = node.get('@type', [])
    return {types} if isinstance(types, str) else set(types)

def apply_routes(meta):
    p = os.path.join(ROOT, "vercel.json")
    config = json.loads(read(p))
    additions = [
        ("rewrites", {"source": public_path(meta), "destination": "/Blog/" + meta["slug"]}),
        ("redirects", {"source": "/Blog/" + meta["slug"], "destination": public_path(meta), "permanent": True}),
    ]
    changed = False
    for collection, rule in additions:
        existing = [item for item in config[collection] if item["source"] == rule["source"]]
        if existing:
            if existing != [rule]:
                raise SystemExit(f"ROUTING GATE FAIL: conflicting route {rule['source']}")
        else:
            config[collection].append(rule)
            changed = True
    if changed:
        write(p, json.dumps(config, indent=2) + "\n")

def apply_sitemap(meta):
    p = os.path.join(ROOT, "sitemap.xml"); sm = read(p); NL = nl_of(sm)
    if f"<loc>{BASE}{public_path(meta)}</loc>" in sm: return
    # Adding a card changes the blog index. Leave dates on unrelated pages alone.
    sm = re.sub(r'(<loc>' + re.escape(BASE + '/Blog/') + r'</loc>\s*<lastmod>)([\d-]+)',
                lambda m: m[1] + max(m[2], meta['publish_date']), sm, count=1)
    block = (f"  <url>\n    <loc>{BASE}{public_path(meta)}</loc>\n"
             f"    <lastmod>{meta['publish_date']}</lastmod>\n"
             f"    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n").replace("\n", NL)
    write(p, sm.replace("</urlset>", block + "</urlset>", 1))

def apply_index(meta):
    p = os.path.join(ROOT, "Blog", "index.html"); idx = read(p); NL = nl_of(idx)
    if f'href="{BASE}{public_path(meta)}"' in idx: return
    card = (f'\n            <a href="{BASE}{public_path(meta)}" class="blog-card fade-up">\n'
            f'                <div class="blog-card-body">\n'
            f'                    <div class="blog-card-tag">{meta["tag"]}</div>\n'
            f'                    <h2>{meta["card_title"]}</h2>\n'
            f'                    <p>{meta["card_desc"]}</p>\n'
            f'                    <div class="blog-card-meta">\n'
            f'                        <span class="blog-card-date">{meta["date_label"]} &nbsp;&bull;&nbsp; {meta["readtime"]}</span>\n'
            f'                        <span class="blog-card-read">Read More &rarr;</span>\n'
            f'                    </div>\n                </div>\n            </a>').replace("\n", NL)
    # Keep the visible list and its Blog.blogPost entries in sync.
    pattern = r'<script type="application/ld\+json">(.*?)</script>'
    article = read(os.path.join(ROOT, "Blog", meta["slug"]))
    post = next(node for raw in re.findall(pattern, article, re.S) for node in schema_nodes(raw)
                if node_types(node).intersection({'Article', 'BlogPosting'}))
    block = next(match for match in re.finditer(pattern, idx, re.S) if '"blogPost"' in match[1])
    schema = json.loads(block[1], object_pairs_hook=unique_fields)
    blog = next(node for node in schema.get('@graph', [schema]) if node.get('@type') == 'Blog')
    entry = {key: post[key] for key in ('headline', 'author', 'datePublished')}
    entry.update({'@type': 'BlogPosting', 'url': BASE + public_path(meta)})
    blog['blogPost'].insert(0, entry)
    updated = json.dumps(schema, ensure_ascii=False, indent=2).replace('<', '\\u003c').replace('\n', NL)
    idx = idx[:block.start(1)] + NL + updated + NL + idx[block.end(1):]
    anchor = '<div class="blog-grid">'; i = idx.index(anchor) + len(anchor)
    write(p, idx[:i] + card + idx[i:])

def validate_schema(src_path, slug):
    """Schema-validation build gate: every JSON-LD block in a page must parse,
    and the page must carry an article and breadcrumbs. FAQ markup is optional.
    A failure raises, which fails the Actions run and stops the publish."""
    import re as _re
    t = read(src_path)
    canonical = _re.findall(r'<link\b[^>]*rel="canonical"[^>]*href="([^"]+)"', t)
    expected = BASE + public_path({"slug": slug})
    if canonical != [expected]:
        raise SystemExit(f"CANONICAL GATE FAIL [{slug}]: expected {expected}")
    if '/assets/site-consent.js' not in t or any(marker in t.lower() for marker in
            ('callrail.com', 'bv-attr.js', 'bvg_lead_pending', 'googletagmanager.com', 'oaiq.min.js',
             'phone-click.php', 'fonts.googleapis.com', 'fonts.gstatic.com',
             'bloomview', '/api/lead-log', 'sbs-share', 'g-lydbn7kgbn')):
        raise SystemExit(f"PRIVACY GATE FAIL [{slug}]: use the shared consent and measurement scripts")
    blocks = _re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, _re.S)
    if not blocks:
        raise SystemExit(f"SCHEMA GATE FAIL [{slug}]: no JSON-LD found")
    types = set()
    for b in blocks:
        try:
            nodes = schema_nodes(b)
        except Exception as e:
            raise SystemExit(f"SCHEMA GATE FAIL [{slug}]: invalid JSON-LD ({e})")
        for node in nodes:
            kinds = node_types(node)
            if kinds.intersection({'Article','BlogPosting'}) and not all(node.get(k) for k in ('headline','author','datePublished')):
                raise SystemExit(f"SCHEMA GATE FAIL [{slug}]: missing article details for blog index")
            types.update(kinds)
    missing = {"BreadcrumbList"} - types
    if not types.intersection({"Article", "BlogPosting"}):
        missing.add("Article or BlogPosting")
    if missing:
        raise SystemExit(f"SCHEMA GATE FAIL [{slug}]: missing schema types {sorted(missing)}")
    print(f"  schema gate OK [{slug}]: {sorted(types)}")

def regate_outputs(meta):
    """Post-transform gate: apply_sitemap()/apply_index() rewrite files AFTER validate_schema()
    ran, so their OUTPUT is re-checked here. Any failure raises, which fails the Actions step
    before the commit/push step runs, so nothing ships."""
    import re as _re, xml.etree.ElementTree as _ET
    slug = meta["slug"]
    try:
        root = _ET.fromstring(read(os.path.join(ROOT, "sitemap.xml")).encode("utf-8"))
    except Exception as e:
        raise SystemExit(f"POST-TRANSFORM GATE FAIL [{slug}]: sitemap.xml does not parse ({e})")
    locs = [el.text for el in root.iter() if el.tag.endswith("loc")]
    if locs.count(BASE + public_path(meta)) != 1:
        raise SystemExit(f"POST-TRANSFORM GATE FAIL [{slug}]: sitemap <loc> count != 1")
    validate_schema(os.path.join(ROOT, "Blog", slug), slug)
    for p in (os.path.join(ROOT, "Blog", "index.html"), os.path.join(ROOT, "Blog", slug)):
        t = read(p)
        if len(_re.findall(r"<h1[\s>]", t)) != 1:
            raise SystemExit(f"POST-TRANSFORM GATE FAIL [{slug}]: {os.path.basename(p)} does not carry exactly one <h1>")
        for b in _re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, _re.S):
            try: json.loads(b, object_pairs_hook=unique_fields)
            except Exception as e:
                raise SystemExit(f"POST-TRANSFORM GATE FAIL [{slug}]: invalid JSON-LD in {os.path.basename(p)} ({e})")
    print(f"  post-transform gate OK [{slug}]")

def main():
    manifest = json.load(io.open(os.path.join(SCHED, "manifest.json"), encoding="utf-8"))
    today = (datetime.date.fromisoformat(os.environ["PUBLISH_TODAY"])
             if os.environ.get("PUBLISH_TODAY") else datetime.datetime.utcnow().date())
    published = []
    for meta in manifest.get("posts", []):
        slug = meta["slug"]
        dest = os.path.join(ROOT, "Blog", slug)
        src = os.path.join(SCHED, slug)
        if os.path.exists(dest):                      # already published earlier
            if os.path.exists(src) and not DRY: os.remove(src)
            continue
        if datetime.date.fromisoformat(meta["publish_date"]) > today:   # not due yet
            continue
        if not os.path.exists(src):
            print(f"WARN: due but queued file missing: {slug}"); continue
        print(("[DRY] would publish: " if DRY else "publishing: ") + f"{slug} (due {meta['publish_date']})")
        validate_schema(src, slug)                     # SCHEMA VALIDATION GATE (fails the build on invalid/missing JSON-LD)
        if DRY: continue
        os.replace(src, dest)                          # move out of queue into Blog/
        apply_routes(meta); apply_sitemap(meta); apply_index(meta)
        regate_outputs(meta)                           # re-run the gates on the transformed output
        published.append(slug)
    if not DRY and not published:
        print(f"No posts due as of {today}.")

if __name__ == "__main__":
    main()
