# Blog — rkoripalli.github.io/blog

Personal blog: engineering, woodworking, and home automation build logs. Public site — this is the
one project in the workspace that is **not** on the homelab.

Live: `https://rkoripalli.github.io/blog/` (GitHub Pages project site — the root
`rkoripalli.github.io` intentionally 404s). Repo: `github.com/rkoripalli/blog`, branch `main`.

## Stack

- **Astro** (static output) with a custom **Blueprint** theme. Node 22+, `npm ci` after a fresh clone.
  Migrated from Hugo + PaperMod on 2026-11-13; the old Hugo files are parked in
  `_Delete-me-2026-11-13/hugo/` (not built, safe to delete once o confirms).
- `package.json` pins `overrides: { "css-what": "8.1.0" }` (HOM-3285). Astro pulls `svgo` > `css-select` > `css-what` 7.0.0, which `npm audit` flags (GHSA-4x64-245j-54h4, GHSA-2xp8-p559-r942, GHSA-9j36-46c5-8qff). Override is in place; 8.1.0 is ESM-only, needs Node >= 20.19. Drop it once svgo ships a fixed css-what.
- Local preview: `npm run dev` → `http://localhost:4321/blog/` (note the `/blog/` base).
  `npm run build` writes `dist/`.
- Config: `astro.config.mjs` (`site`, `base: '/blog'`, `trailingSlash: 'always'`). Site-wide text
  (title, tagline, Buttondown username, social links) lives in `src/lib/site.ts`.
- Dependency pins (checked 2026-12-14, HOM-3281):
  - **TypeScript stays on 6.x.** `@astrojs/check` 0.9.12 peers on `typescript ^5 || ^6`, so `npm ci` fails on 7.
    `.github/dependabot.yml` ignores `typescript` 7.x (HOM-3159); drop that ignore once `@astrojs/check` allows 7.
  - **css-what.** Astro pulls `svgo` 4.1.0 > `css-select` 6 > `css-what` 7.0.0, which npm audit flags (fixed in 8.1.0).
    The fix used in the bagels repo is `"overrides": { "css-what": "8.1.0" }` in `package.json`; 8.1.0 has the same API
    but is ESM-only and needs Node >= 20.19 (this repo is on Node 22). Not applied here yet: HOM-3285.

### Layout of the repo

- `src/content/posts/*.md|.mdx` — posts (content collection, schema in `src/content.config.ts`).
- `src/pages/` — `index.astro` (home), `posts/` (index + `[slug]`), `tags/`, `search.astro`,
  `index.xml.ts` (RSS), `search.json.ts`, `404.astro`.
- `src/layouts/Base.astro` — head/meta/OG, header, footer. `src/components/` — `PostCard`,
  `Subscribe` (Buttondown), `FrameDecoder` (interactive figure).
- `src/styles/blueprint.css` — the whole theme; tokens at the top.
- `src/lib/remark-base-path.mjs` prefixes `/images/...` with `/blog`;
  `src/lib/rehype-figures.mjs` turns image-only paragraphs into numbered `FIG n` figures (alt = caption).
- `public/` — images, favicon set, `og-default.png` (default link preview), `robots.txt`.

### URLs that must not change

- Posts: `/blog/posts/<file-name>/` (same as Hugo). Tags: `/blog/tags/<slug>/`.
- RSS: `/blog/index.xml` — **Buttondown's RSS-to-email automation watches this exact URL.**

## Deploy

`git push main` → `.github/workflows/deploy.yml` (npm ci, astro build, Pages) → GitHub Pages.
**Every push to main publishes immediately.** Work on a branch and get o's OK before merging.

## Theming — Blueprint

Navy drafting sheet (`#0b2545`) with a two-scale grid, cyan linework (`#8cbeff`), yellow markups
(`#ffd166`). Barlow Condensed (uppercase display), IBM Plex Sans (body), IBM Plex Mono (labels,
title blocks). Posts are "sheets" numbered oldest = 001; cards and post headers carry an
engineering title block (date / read time / sheet). Single dark theme by design.

## Interactive figures

Write the post as `.mdx` and import components, e.g.
`import FrameDecoder from '../../components/FrameDecoder.astro';` then `<FrameDecoder ... />`.
Components ship plain HTML plus a small script; keep them working without JS where possible.

## Writing posts

- Copy an existing post's frontmatter into `src/content/posts/<slug>.md` (or `.mdx` for interactive
  figures). Posts need `title`, `date`, `tags`; `description` (one sentence, used for cards, RSS
  and link previews) and `cover.image` / `cover.alt` are strongly recommended. The build fails on
  missing/invalid frontmatter, which is intended.
- Images: `public/images/<post-slug>/`, referenced as `/images/<post-slug>/name.png`.
- Voice: first-person, humble maker/engineer build logs. Write like `posts/lumber-rack.md`.
- **Privacy rule — posts are public.** Never include internal IPs, hostnames, VLAN layouts,
  tokens/keys, camera positions, or floor-plan-level home-security detail. Projects can be
  described architecturally ("an LXC on Proxmox") without the specifics in the homelab KB.

## Email subscriptions (Buttondown)

`src/components/Subscribe.astro`, shown on the home page, post pages and the log index when
`SITE.buttondownUsername` is set in `src/lib/site.ts`. New-post emails come from Buttondown's
RSS-to-email automation watching `https://rkoripalli.github.io/blog/index.xml` (configured in the
Buttondown dashboard, not in this repo).

## UI screenshots

`.github/workflows/ui-screenshots.yml` (HOM-752) renders the blog at the PR base and head with
Playwright and uploads the PNGs for review. Informational only — not a required check, no secrets.
It runs `scripts/ui_screenshots_ci.sh base|pr`, which builds the checkout, serves it with
`astro preview` on 127.0.0.1:4321, and shoots the pages in `tests/fixtures/ui` via
`scripts/ui_screenshots.py`. The script blocks every network host except localhost and the Google
Fonts hosts (the theme's fonts come from there). If you change pages, layouts or styles, expect a
PR to produce screenshots; if you add a new external resource, the allow-list in
`ui_screenshots.py` must be updated deliberately.

Run locally (preview in one shell, script in another):

```
npm ci && npm run build && ASTRO_TELEMETRY_DISABLED=1 npx astro preview --host 127.0.0.1 --port 4321
pip install playwright && python -m playwright install chromium
python scripts/ui_screenshots.py --base-url http://127.0.0.1:4321 --out shots/local --fixtures tests/fixtures/ui
```

UI gate (HOM-1136): `scripts/ui_screenshots.py` injects the vendored Impeccable detector (`scripts/vendor/impeccable-detect.js`, Apache-2.0, sha256-pinned, see `scripts/vendor/README.md`) via `scripts/ui_detect.py` and writes `<shot>.findings.json` beside each PNG. `scripts/ui_gate.py` scores base vs PR per shot (warnings x1 + errors x3, advisory excluded, `.impeccable/config.json` `detector.ignoreRules` honoured), pixel-diffs the PNGs and writes a table to the job summary. The `label` job adds `ui-review` only when a page scores worse, a new page has findings, or more than 5% of a page's pixels change. It never fails the PR. The label job is the only write token (`pull-requests: write`, no checkout, one boolean output). The `ui-review` label must exist in the repo. No base shots = no baseline = no label.

UI PRs: attach the before/after PNGs to a Paperclip review issue for Pixel Pablo.

## Backlog

Work is tracked as Paperclip issues in project **Blog** (company "Home Trial", `http://127.0.0.1:3100`); the agent reports on its issue. [blog-kb/TODO.md](blog-kb/TODO.md) is a list of proposals for those issues, and [blog-kb/post-ideas.md](blog-kb/post-ideas.md) holds post ideas. User-only tasks go to Todoist via Staple Stan (Inbox › Blog section).

## Local model first

- **Local model first:** use the `local-llm` MCP via the `local-offload` skill before reading or sorting bulk text yourself; Claude keeps judgment, design and shipped code.
- **Design/UI loops:** send every screenshot to `describe_image` (vision) with a precise checklist (what must be visible, aligned, legible, unclipped). Look yourself only when it flags a problem, for the final review, or for a taste call.
- **Large dumps** (HA states, Proxmox/UniFi listings, logs, changelogs): send them to `extract_json`, `triage` or `summarize` instead of reading them.

## File layout

- Site source: `src/` (pages, layouts, components, styles, lib) and `astro.config.mjs`. Published posts: `src/content/posts/` (public, no internal IPs or hostnames). Static assets and post images: `public/`. Ideas: `blog-kb/`.
- `dist/` and `node_modules/` are generated; never edit them. Personal paperwork: none needed.
