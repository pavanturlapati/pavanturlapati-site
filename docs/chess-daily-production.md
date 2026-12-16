# Daily chess replay production

## Operating model

One scheduled workflow, `.github/workflows/sync-chesscom.yml`, runs at **04:43 UTC** every day (11:43 PM EST / 12:43 AM EDT), and can also run manually on main. GitHub schedules are best-effort. No ChatGPT session, AI video generator, LLM, voice service, or paid rendering API is needed.

Production video publishing is enabled on main. Set the repository Actions variable **CHESS_PUBLISH_PAUSED=true** to pause video uploads; statistics synchronization continues. Remove it or set it to false to resume. The previous CHESS_PUBLISH opt-in variable is superseded by this explicit pause switch. The Python entrypoint still requires main and CHESS_PUBLISH=true, which the guarded workflow passes internally.

## Pipeline

1. Synchronize Chess.com statistics and commit changes.
2. Fetch publicly available completed standard chess games for the configured player. Parse PGN data and game result.
3. Select at most the two newest previously unseen games since the discovery watermark. Older games in that batch are marked skipped; historical POCs are seeded from the manifest, including already published Meta IDs. On first activation, games since the latest recorded replay are eligible. Pending games can be retried in a later batch, up to two per run; already published destinations are not repeated. No new or pending games means no video generation.
4. Install open-source rendering dependencies only when the plan has pending games: python-chess, Stockfish, CairoSVG, Pillow, FFmpeg.
5. Analyze completed moves using local Stockfish (depth 12; modern Stockfish uses NNUE chess evaluation, not generative AI). Fixed evaluation-drop rules select up to three spaced critical moves. Render each game once with the approved board-first 720x1280 design; normal moves are fast, critical moves and responses pause longer. A deterministic story hook is selected from the same Stockfish evaluations (actual SAN, mover, equity change and outcome). The opening/final overlay and social captions share the hook. Measurable reversals and blunders can receive chess annotations; unsupported claims fall back to the simple result title. No invented moves. The selected hook is stored in the publishing ledger. Result expressions are drawn by code. No names or ratings appear in the video; no music or speech. A silent AAC track is used for compatibility. Duration depends on game length.
6. Publish the same MP4 to all four direct API destinations concurrently, using up to four threads on a single Linux runner. Games themselves are processed one at a time. Template text shows the outcome and game ID (public cross-reference) and links to the chess page. No AI-generated narration, music or imagery.

| Destination | Method |
| --- | --- |
| YouTube | Dedicated @ptchess56 authorization and resumable Data API upload; verify authenticated channel and existing marker to avoid duplicates |
| Facebook | Page Reels API binary upload |
| Instagram | Direct resumable MP4 upload with Page access token |
| Threads | Temporary public GitHub release asset, then container polling and publishing; release/tag removed after use |


7. Store per-game/per-platform intent, container and publication IDs in `data/chess-publishing-state.json`, committing before irreversible upload and after acceptance. Never blindly retry uncertain writes. YouTube uncertain records are reconciled by looking for existing uploads; other uncertain records require manual reconciliation. Errors are recorded and the job signals failure after processing independent destinations where possible; a Git persistence failure blocks new upload intents and stops subsequent games after in-flight workers finish. Requests whose intent was already committed may still finish; their uncertain receipts must be reconciled. All ledger mutations and Git writes are serialized by a lock.
8. The website displays chess statistics and analysis only, without chess video cards or links to individual YouTube replays. The daily workflow no longer writes the replay manifest; video IDs remain in the publishing ledger for duplicate prevention. After social publishing completes, website deployment is triggered only by changed chess statistics (even if an independent platform failed).

TikTok is excluded entirely from production. No vidIQ integration, approval, or subscription is needed for this workflow. Historical POC publication receipts are retained only for audit.

## YouTube channel migration

Only @ptchess56 is permitted for new chess uploads. The workflow requires three separate repository secrets: `CHESS_YOUTUBE_CLIENT_ID`, `CHESS_YOUTUBE_CLIENT_SECRET`, and `CHESS_YOUTUBE_REFRESH_TOKEN`. No fallback to the music credentials is allowed. The adapter compares the authenticated channel ID to the public handle lookup and explicitly denies the old music channel. Missing or invalid authorization leaves YouTube pending and does not prevent independent Meta destinations from publishing; the run reports the failure for follow-up. Verify the new connection with the read-only YouTube connection check before relying on the next scheduled upload. Historical publication receipts remain in the ledger. The separate one-time migration is not part of daily publishing.

## Operations

- Watch [Sync Chess.com Actions runs](https://github.com/pavanturlapati/pavanturlapati-site/actions/workflows/sync-chesscom.yml).
- A GitHub run can fail after one or more posts succeeded; inspect persisted destination states before retrying.
- If a run is interrupted during Threads staging, inspect and remove only its temporary chess-stage release/tag after reconciling publication. Normal completion cleans it up.
- Secrets remain in GitHub Actions secrets; do not print or commit their values. Meta tokens may need renewal; the API enforces permissions and quotas.
- Public standard GitHub-hosted runners and existing API quotas are the intended zero-additional-cost path. No paid AI or permanent MP4 storage is required.
- Separate detailed game analysis remains on the existing website; the video is only a short replay.

## Inputs and outputs

`scripts/chess-replay/daily.py`: discovery, selection and deduplication.
`scripts/chess-replay/render.py`: local analysis and rendering.
`scripts/chess-replay/youtube.py` and `meta.py`: direct API adapters.
`scripts/chess-replay/orchestrate.py`: durable state, rendering and publishing.
`data/chess-publishing-state.json`: operational ledger.
`data/chess-replays.json`: legacy replay manifest retained for historical reference and initial ledger fallback; not used by the website or updated by daily publishing.
The chess page and homepage no longer render the legacy replay component.
