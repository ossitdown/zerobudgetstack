# ZeroBudgetStack: free affiliate site + Pinterest kit

Everything here runs at $0.

## What's inside
- `docs/` – the finished website (3 articles, disclosure page, RSS feed, 6 pin images). GitHub Pages serves this folder.
- `pinterest-bulk-upload.csv` – 6 pins scheduled one per day, ready for Pinterest's free "Bulk create Pins" tool.
- `content/articles.json` – the article text. Add new articles here.
- `config.json` – your site URL, affiliate link and board name.
- `tools/build.py` – rebuilds the site, pins and CSV: `python3 tools/build.py`

## One-time setup (all free)
1. **systeme.io:** sign up free at systeme.io and open the Affiliate dashboard. Copy your link (format `systeme.io/?sa=...`).
   Add your payout method there (wire transfer to your Payoneer USD receiving details) [VERIFY].
2. **GitHub:** create a free account and a public repo named `zerobudgetstack`. Upload this folder.
   Then go to Settings → Pages → Deploy from branch → `main` / `docs`.
3. Put your real GitHub username and affiliate link in `config.json`, then rebuild (or ask Claude to).
4. **Pinterest:** create a free business account and a board named exactly "Start an Online Business With $0".
   Then go to Settings → Bulk create Pins and upload `pinterest-bulk-upload.csv`.
5. Optional autopilot: go to Pinterest Settings → Bulk create Pins → Auto-publish (RSS) and add `https://YOUR-USERNAME.github.io/zerobudgetstack/feed.xml`.
   New articles then become pins automatically.

## Rules to stay safe on Pinterest
- Keep the disclosure on every page (already built in) and `#affiliate` in pin descriptions.
- Moderate volume: 1–3 pins a day, no mass-posting.
- Link pins to your own articles, not straight to the affiliate link.
