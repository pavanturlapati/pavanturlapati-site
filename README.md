# pt-site

Personal website for Pavan Turlapati: articles, a personal journal, short opinions, a wall of quotes, project write-ups,
a weekly bulletin, a Hobbies hub for Animation, Chess and Movies, and a résumé. Built with [Astro](https://astro.build)
as a fully static site, hosted free on GitHub Pages at
<https://pavanturlapati.com>.

The Vedanta study notes are a separate MkDocs site in the
`my-journey-through-vedanta` repo, served from
<https://vedanta.pavanturlapati.com>.

## Run it

Needs Node 22.12 or newer.

```sh
npm install
npm run dev      # http://localhost:4321, drafts are visible here
npm run check    # type-check
npm run build    # production build into dist/
```

## Add content

Everything is a Markdown file (quotes are one JSON file). Commit and push to
`main`, and the site redeploys itself.

| What | Where | Frontmatter |
|---|---|---|
| Article (professional) | `src/content/articles/<slug>.md` | `title`, `description`, `date`, `tags`, optional `linkedin`, `draft` |
| Journal entry (personal, including stories) | `src/content/journal/<slug>.md` | `title`, `description`, `date`, `tags`, optional `linkedin`, `draft` |
| Opinion | `src/content/notes/YYYY-MM-DD-<slug>.md` | `date`, optional `x`, `draft` |
| Project | `src/content/projects/<slug>.md` | `title`, `description`, `date`, optional `linkedin`, `draft` |
| Animation episode | `src/content/animation/<slug>.md` | `title`, `description`, `date`, `youtubeId`, `duration`, `image`, `imageAlt`, `project`, optional `draft` |
| Weekly edition | `src/content/weekly/YYYY-MM-DD.md` | `title`, `description`, `date`, optional `linkedin`, `draft` |
| Quote | `src/content/quotes.json` | `id`, `text`, optional `category`, `favorite`, `date` |

- Wednesday technical articles follow the [locked editorial template](templates/technical-article.md), including independent section-by-section review, revisions, and release readiness checks before publication.
- Sunday evening Music Studio LinkedIn posts follow the [Music Studio template](templates/music-studio-linkedin.md), with a weekly 23:00 UTC (6 PM EST / 7 PM EDT) workflow. Only a dated, approved song in `data/music-linkedin/` can publish; Saturday is preparation only and Friday's Weekly Mashup video stays unchanged.
- A note has no title. Its text is the body of the file.
- A project write-up follows a fixed outline (`templates/project.md`): Project
  name, Objective, Tech stack, Approach, Benefits, Limitations, Conclusion.
  Start one with `npm run new:project -- my-project-name`. It creates a draft
  with `TODO` markers; replace them all, then remove `draft: true`.
  Before publishing, check that it has no client or employer names, no IDs or
  keys, no revenue figures and no links to private repos (generic docs links
  are fine), and that any numbers are real or marked as estimates.
- `tags` must come from the lists in `src/config.ts` (`articleTags` for
  articles, `journalTags` for the journal). Add a tag there first. A typo fails
  the build rather than silently creating a new tag. Stories go in the journal
  with the `story` tag.
- Unknown frontmatter keys also fail the build, so a typo like `drafft: true`
  can't publish a draft by accident.
- `draft: true` entries show in `npm run dev` but never in a production build.
- After sharing on LinkedIn or X, paste the post URL into `linkedin:` (articles, journal) or `x:` (opinions) and the site links to it.

Example note:

```md
---
date: 2026-10-01
---

A test that never fails is not a safety net. It's decoration.
```

Projects live at `/projects/`. The old `/feed/` address redirects there. The
old `/blog/` and `/writing/` addresses redirect to `/articles/`.

## Quotes

`/quotes/` shows a few of the quotes in `src/content/quotes.json` at a time
(`quoteSetSize` in `src/config.ts`, currently 5), in a random layout. "More
quotes" shows another set without a page reload and goes through the whole
archive before repeating one. Add a quote by appending an object with the next
unused `id` and the `text`. `category` is optional, must come from
`quoteCategories` in `src/config.ts`, and is not shown. There is deliberately no
author field. A wrong or unknown field fails the build.

The selection and layout rules are in `src/lib/quotes.ts`. Randomness happens
in the browser; the page is also rendered with one set at build time for
search engines and visitors without JavaScript.

The navigation groups Journal, Opinion, Quotes and Hobbies under **Personal**
(`nav` in `src/config.ts`). Hobbies is a landing page linking to:

- `/hobbies/animation/`: newest-first video gallery and individual episode pages.
- `/hobbies/chess/`: Chess.com ratings, progress, recent games and openings.
- `/hobbies/movies/`: Letterboxd film diary, ratings and reviews. The old
  `/watching/` URL redirects here.

To add an animation, create `src/content/animation/<slug>.md` using an existing
entry as a model. `youtubeId` is the video's 11-character ID, `duration` is a
readable label such as `1 minute`, and `image` points to a local image in
`public/`. `project` is the slug of its behind-the-scenes article in Projects.
The short Markdown body introduces the story; keep the detailed production
write-up in Projects. Both the gallery and Hobbies preview update automatically.
Use `draft: true` to keep an episode out of the production site.

## Weekly Mashup

Tuesday at 11:00 UTC the scheduled workflow drafts, validates, builds and deploys the text issue, then sends a text-only LinkedIn update with the website URL. The workflow needs at least three readable stories. A manual run with no date generates review files only. The public repository's Actions artifacts must contain public-safe material only.

1. Run npm run weekly to collect a seven-day window and generate a local draft under .weekly/YYYY-MM-DD/. The date uses New York time at collection. Local mode defaults to a linked reading list without paid calls. Set WEEKLY_WRITER=local for a running Ollama server on 127.0.0.1:11434 and optionally set OLLAMA_MODEL. Set WEEKLY_WRITER=claude to use one metered call. The scheduled job defaults to Claude unless the repository variable WEEKLY_WRITER is off. No paid retries. The usage estimate in review.json is not an invoice. If writing fails, review the link-only fallback.
2. The collector reads the feeds in scripts/weekly-sources.mjs plus public GitHub releases. The editor ranks by relevance, practical value, authority, novelty, impact and age. It checks the previous 60 days for repeats, limits publisher concentration and excludes inaccessible stories. Public highlights come from the published site collections, Git history, the music channel matched to data/music.json, public releases, Vedanta, Letterboxd and chess. Story dates depend on full Git history. Use a clean checkout and review dates and links.
3. Review preview.html, edition.md, linkedin.txt and review.json. Keep private-journal.md local. Never include restricted information or credentials in the public repository or workflow. A local editor.json may include picks (an ordered array of eligible source URLs), activity (public URL to description), and signedNote (included only with authorApproved set to true). An optional copy object contains headline, opening, experiment, expected, teaser, question, takeaway and briefs, one summary/action pair per pick. Re-run npm run weekly:generate on the same input. Copy reviewed work before regenerating. Test with node --test scripts/weekly.test.mjs.
4. The Friday companion runs in PT AI Presenter at 05:00 America/New_York on the signed-in Windows computer. It reads that Tuesday’s article from main, renders V3.1 with captions, publishes to @ptmusic56, adds the upload to pt - weekly and dispatches this workflow with share_date and video_id. The site deploys the embedded video before the second LinkedIn post. Voice files and Google authorization stay on the computer.
5. To recover a failed handoff, check the existing post and the workflow logs first. Retry the same Tuesday date with no video ID for the text update, or with the published video ID for Friday. The linkedin and videoLinkedin fields independently prevent reposting when recorded. If LinkedIn accepted a post but saving its receipt failed, record its URL before retrying. The workflow explicitly dispatches Pages after bot commits. Run node --test scripts/weekly*.test.mjs for release checks.

**Setup**

- **No API key is stored.** In GitHub Actions the script uses Anthropic's
  [Workload Identity Federation](https://platform.claude.com/docs/en/manage-claude/wif-providers/github-actions):
  the job gets a short-lived GitHub OIDC token and exchanges it for a
  short-lived Anthropic token. One-time setup in the Claude Console (Settings >
  Workload identity > Connect workload > GitHub Actions):
  - Issuer: `https://token.actions.githubusercontent.com` (discovery mode).
  - Rule match: `subject_prefix` `repo:pavanturlapati/pavanturlapati-site:ref:refs/heads/main`,
    audience `https://api.anthropic.com`, claims `repository_owner` =
    `pavanturlapati`. Keep it this narrow: the repo is public.
  - Scope `workspace:inference` is enough (the script only calls Messages).
  - Then add the IDs as repository **variables** (not secrets):
    `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID`,
    `ANTHROPIC_SERVICE_ACCOUNT_ID`, and `ANTHROPIC_WORKSPACE_ID` (the last
    only needed if the rule covers more than one workspace).
    `gh variable set NAME --body VALUE` works.
- For local Claude calls only, set ANTHROPIC_API_KEY in the shell. Never store it in source control.

**LinkedIn** (one-time setup, then a renewal about every 2 months)

Posting uses LinkedIn's official API with a member token. LinkedIn access
tokens last 60 days and cannot be refreshed automatically for a normal app, so
the token has to be renewed by hand before it expires. The workflow prints a
warning 14 days before `LINKEDIN_TOKEN_EXPIRES` and fails with a clear message
if the token is dead (the site edition is still published first).

1. Create an app at <https://www.linkedin.com/developers/apps> (it asks for a
   LinkedIn Company Page to associate it with). On the Products tab, add
   "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect".
2. Developer portal > Tools > Token generator: create a token for your app
   with the scopes `openid`, `profile` and `w_member_social`.
3. Find your author URN. In PowerShell, without pasting the token anywhere
   else:
   ```powershell
   $env:LINKEDIN_ACCESS_TOKEN = Read-Host "Token"
   node scripts/linkedin-whoami.mjs
   ```
4. Store it:
   ```sh
   gh secret set LINKEDIN_ACCESS_TOKEN                       # prompts for the value
   gh variable set LINKEDIN_AUTHOR_URN --body "urn:li:person:<id>"
   gh variable set LINKEDIN_TOKEN_EXPIRES --body "YYYY-MM-DD"  # 60 days from today
   ```
5. To renew: repeat steps 2 and 4 (the secret and the expiry date).

If authorization is unavailable, leave the post in review.

## Letterboxd

`scripts/sync-letterboxd.mjs` reads the public feed for `infi56` and merges it
into `data/letterboxd.json`. Letterboxd only publishes the latest ~50 entries,
so the script keeps everything already saved. The GitHub Action
`sync-letterboxd.yml` runs it four times a day (05:17, 11:17, 17:17 and 23:17
UTC, since GitHub's scheduler often delays or drops runs), commits any change,
and triggers a deploy.
Run it by hand with `npm run sync:letterboxd`.

## Chess.com

`scripts/sync-chesscom.mjs` reads the public Chess.com API for `ptspam` (profile,
ratings and every monthly game archive, about 30 requests) and overwrites
`data/chesscom.json`. The Hobbies page shows ratings, a rapid rating chart (plain
SVG, drawn at build time), a strip of the last 30 results and the most played
openings (families with at least 20 games, `MIN_OPENING_GAMES` in the script). The GitHub Action
`sync-chesscom.yml` runs it four times a day (05:43, 11:43, 17:43 and 23:43 UTC),
commits any change and triggers a deploy. Run it by hand with
`npm run sync:chesscom`.

## Export résumé image

For LinkedIn's Featured section, the résumé page can be exported as a PNG:

```sh
npm run build
npm run export:resume   # full résumé, about 3200 x 4700 px
npm run export:hero     # shorter card for the Featured tile, about 3200 x 2200 px
```

The build must run first, because the scripts serve `dist/`. They use
headless Chrome, so Chrome (or Edge) needs to be installed. Output goes to
`exports/pavan-turlapati-resume.png` and `exports/pavan-turlapati-hero.png`.
`exports/` is git-ignored.

The hero export hides panels by position (`:nth-child(n+2)`). If you add or
move panels in the first two columns of the résumé, check the hero image again.

### Social preview image

`public/og-image.png` (1200 x 628) is the image LinkedIn, X and other sites
show when the site is shared. It is the top 1675 px of the hero export, scaled
down. It does not update itself. After a visible change to the résumé header,
stats or first panels, re-export the hero and regenerate it:

```sh
node -e "const s=require('sharp');s('exports/pavan-turlapati-hero.png').extract({left:0,top:0,width:3200,height:1675}).resize(2400,1256).png({compressionLevel:9}).toFile('exports/pavan-turlapati-card.png').then(()=>s('exports/pavan-turlapati-card.png').resize(1200,628).png({compressionLevel:9}).toFile('public/og-image.png'))"
```

`sharp` comes with Astro. `exports/pavan-turlapati-card.png` is the same crop
at 2400 x 1256, used as the LinkedIn Featured card. After a change, LinkedIn
caches the old preview. Refresh it with the Post Inspector at
<https://www.linkedin.com/post-inspector/>.

## Settings you may want to change

`src/config.ts` holds the name, tagline, email, social links, navigation and
the Vedanta URL. The résumé is a single web page, `src/pages/resume/index.astro`,
styled by `src/styles/resume.css`. There is no PDF to keep in sync; use the
browser's Print, then Save as PDF, if someone asks for one.

## robots.txt

`public/robots.txt` blocks AI training crawlers (`GPTBot`, `ClaudeBot`,
`anthropic-ai`, `CCBot`, `Google-Extended`, `Applebot-Extended`,
`meta-externalagent`, `Bytespider`). It allows the lookup bots that fetch pages
when someone asks an AI assistant about the site (`ChatGPT-User`,
`Claude-User`, `OAI-SearchBot`, `PerplexityBot`) and normal search engines. The
Vedanta repo has the same policy in `docs/robots.txt`.

## Hosting and DNS

All of this is already set up. It is kept here in case something needs
rebuilding.

- **GitHub repo:** `pavanturlapati/pavanturlapati-site`, `main` branch.
- **GitHub, Settings, Pages:** *Source* is **GitHub Actions**, custom domain
  `pavanturlapati.com`, *Enforce HTTPS* on. With Actions publishing,
  `public/CNAME` is ignored but harmless.
- **Cloudflare DNS** for `pavanturlapati.com`, every record set to
  **DNS only** (grey cloud) so GitHub can issue the certificate:
  - four `A` records on `@`: `185.199.108.153`, `185.199.109.153`,
    `185.199.110.153`, `185.199.111.153`;
  - four `AAAA` records on `@`: `2606:50c0:8000::153`, `2606:50c0:8001::153`,
    `2606:50c0:8002::153`, `2606:50c0:8003::153`;
  - a `CNAME` for `www` pointing at `pavanturlapati.github.io` (without the
    repo name);
  - a `CNAME` for `vedanta` pointing at `pavanturlapati.github.io`;
  - a `TXT` record on `@` for Google Search Console verification. Leave it in
    place.
- **Vedanta repo** (`my-journey-through-vedanta`): `docs/CNAME` contains
  `vedanta.pavanturlapati.com`, `mkdocs.yml` has
  `site_url: https://vedanta.pavanturlapati.com/`, footer links are relative to
  the site root (`/about/...`), and its Pages custom domain is set with
  *Enforce HTTPS* on.
- **Google Search Console:** a Domain property for `pavanturlapati.com` covers
  both sites. Submitted sitemaps: `https://pavanturlapati.com/sitemap-index.xml`
  and `https://vedanta.pavanturlapati.com/sitemap.xml`.

Check GitHub's current custom-domain guide if any of the DNS values change.

## Backlog

`TODO.md` is a local backlog. It is listed in `.gitignore`, so it is not
pushed.
