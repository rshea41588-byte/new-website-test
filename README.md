# Shea Business Solutions Website

These are the source files for the [Shea Business Solutions website](https://www.sheabusinesssolutions.com/). Vercel publishes the site from the production branch, `main`.

## Where to edit

| Folder or file | Contents |
| --- | --- |
| `index.html` | Homepage |
| `pages/services/` | Bookkeeping, payroll, QuickBooks and tax services |
| `pages/service-areas/` | City and neighborhood pages |
| `pages/industries/` | Industry specific service pages |
| `pages/guides/` | Pricing and service selection guides |
| `pages/general/` | Contact, FAQ, reviews and navigation hubs |
| `Blog/` | Published articles and the blog listing |
| `_scheduled/` | Article publishing queue and its publisher |
| `images/`, `fonts/`, `assets/` | Website media, fonts and shared JavaScript |
| `api/` | Cookie preference receipts |
| `thank-you/` | Form confirmation page |
| `tooling/` | Maintenance scripts and layout verification |
| `docs/` | Organization guide, notes, reference files and homepage preview |

## Public addresses

Folder names organize the source files. Each content page has a rewrite in `vercel.json` that serves its clean public address. For example, `pages/services/bookkeeping-services-orlando.html` is served at `/bookkeeping-services-orlando`, and `Blog/what-does-a-bookkeeper-do-orlando.html` is served at `/Blog/what-does-a-bookkeeper-do-orlando`.

Old public addresses ending in `.html` permanently redirect to the matching clean address. Internal links, canonical tags, structured data and the sitemap use clean addresses. Required verification files retain their original addresses. See [the URL migration notes](docs/clean-urls-2026-12-04.md).

Commit page moves and their routing rules together. See [the organization guide](docs/file-organization.md) for the file map and publishing instructions.

## Local checks

Use the shared consent controller for new templates. Send inquiries only through Web3Forms. Keep contact details and Health Check answers out of analytics and ads. Use the dedicated tax form template for tax inquiries. Review vendor settings, disclosure wording and consent receipt retention before releasing changes. Keep private Search Console reports out of this public repository.

Run these commands from the repository folder with Node.js 20 or later and Python 3.12.

```powershell
node tooling/verify-site-layout.mjs
node --test tooling/test-privacy-api.cjs
python tooling/verify-technical-seo.py
python tooling/verify-audit-fixes.py
python tooling/test-clean-urls.py
python _scheduled/publish_due.py --dry-run
```

With Python Playwright and Chromium installed, run `python tooling/verify-privacy-browser.py`, `python tooling/verify-health-check.py` and `python tooling/verify-home-services.py` for offline browser checks. The tests intercept requests and supply local responses for form delivery, maps and measurement. Avoid real customer data in testing.

For a local static preview of the configured redirects and rewrites, run `python tooling/preview-site.py` and open `http://127.0.0.1:8765/`. Vercel's `vercel dev` is also available after installing its CLI and linking this project. The [Vercel CLI guide](https://vercel.com/docs/cli/dev) describes that setup. Check a Vercel preview before publishing routing changes.

## Publishing

Review changes on a working branch and test a Vercel preview before merging into `main`. Publishing requires page changes and `vercel.json` in the same commit. The GitHub workflow also checks approved queued articles daily and commits articles whose publication date has arrived, including their clean routes, legacy redirects, listing cards and sitemap entries.
