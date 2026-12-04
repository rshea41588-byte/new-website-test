# Clean public addresses

Prepared December 4, 2026. This change is local and has not been published.

All 101 content pages now have addresses without `.html`. The homepage remains `/`, and the blog listing remains `/Blog/`. The 103 sitemap entries, internal links, canonical tags, language alternates, social metadata, structured data and agent summary use the clean addresses.

| Previous public address | New public address |
| --- | --- |
| `/services.html` | `/services` |
| `/contact.html` | `/contact` |
| `/bookkeeping-services-orlando.html` | `/bookkeeping-services-orlando` |
| `/privacy-policy.html` | `/privacy-policy` |
| `/Blog/how-much-does-bookkeeping-cost-orlando.html` | `/Blog/how-much-does-bookkeeping-cost-orlando` |

Each previous content address has an explicit permanent redirect to the corresponding clean address. Query parameters are preserved. Existing document section IDs stay the same. Source folder aliases also redirect directly to the clean public addresses.

The source files keep their `.html` filenames. Explicit Vercel rewrites serve them at the clean addresses. Site verification files keep their required original paths, and excluded articles remain excluded. There is no global rule that redirects arbitrary files or missing pages to content.

The scheduled publisher now registers each article's clean rewrite and permanent legacy redirect. It uses the clean address in the listing and sitemap, checks canonical addresses before publication and remains safe to run again. Manifest slugs continue to identify the actual HTML filenames.

## Verification

1. The layout check passed for 101 rewrites and 103 sitemap addresses.
2. The technical SEO check passed for all 103 public pages, canonical addresses, internal links, language alternates, consent boundaries and security headers.
3. The prior audit regression check passed for all 103 pages and 307 menu or FAQ controls.
4. HTTP checks passed for all 101 clean page routes, their legacy redirects, query parameters, source folder aliases and HEAD responses. Homepage and blog aliases, verification files, static assets and missing page responses were also checked.
5. A temporary publishing fixture verified no changes during a dry run, successful clean route registration, clean sitemap and listing output, repeat safety and rejection of a legacy canonical address. The real publication queue was not changed.
6. Browser checks cover the clean homepage, service, location, package, pricing and article addresses, policy destinations and existing contact interactions. Evidence is saved under `docs/previews/clean-urls-2026-12-04/`.

These are local checks. After deployment, verify `/services`, `/services.html`, a blog article and its old address on the Vercel preview, then check production after the approved publication. Search engines will discover the changed addresses through the redirects and sitemap; no immediate indexing or ranking outcome is claimed.

Routing behavior follows Vercel's [redirect configuration](https://vercel.com/docs/routing/redirects) and [rewrite configuration](https://vercel.com/docs/routing/rewrites).
