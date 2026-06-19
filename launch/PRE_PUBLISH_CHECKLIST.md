# Pre-publish checklist

I scrubbed the repo so it's safe to make public. Here's what I already did, and the few things only you can finish.

## ✅ Already done for you
- **Your email removed.** `config.py` no longer hard-codes your address — the SEC User-Agent default is now a placeholder (`you@example.com`). Nothing personal is committed.
- **Company anonymized everywhere.** The site you cloned is never named — scrubbed from the README, methodology, backtest doc, *and* the code/docstrings/viewer. It's referred to only as "a paid stock-ranking site."
- **The data-exposure finding is not published.** That stays private; it's nowhere in the public materials.
- **No secrets / API keys** in the codebase (scanned — clean).
- **`.gitignore`** excludes `.venv/`, `.cache/`, `logs/`, and `__pycache__/` so junk and any local caches won't be pushed.
- **Disclaimers** ("not investment advice") are on the README, LICENSE, case study, and video.

## ▶️ Before you push — your 5 quick steps
1. **Set your real SEC User-Agent as an environment variable** (don't put your email back in the file):
   `export WSF_SEC_UA="Your Name your-real-email@example.com"`  — SEC asks for a real contact, but it lives on your machine, not in the public repo.
2. **Pick the final name.** I used **OpenFactors** as a placeholder (README title + viewer). Find-and-replace it with whatever you launch under, and name the GitHub repo to match.
3. **Verify nothing junk is staged:** after `git init && git add -A`, run `git status` and confirm you do NOT see `.venv/`, `.cache/`, or `logs/`. (The `.gitignore` should handle it.)
4. **Add screenshots to the README** (drag them into GitHub, or an `assets/` folder): the dashboard, a stock's factor breakdown, and the corrected backtest chart (`data/backtest.png`). Visuals dramatically increase repo engagement.
5. **Drop the real links in** once the repo + write-up are live: replace `[REPO LINK]` / `[WRITE-UP LINK]` placeholders in `launch/CASE_STUDY.md`, `launch/YOUTUBE.md`, and `launch/LAUNCH_KIT.md`.

## Optional
- Change the LICENSE copyright line if you want different attribution (currently "Jess Kim").
- The `data/` folder ships with generated outputs so the dashboard works on first open — fine to keep, or delete and let people generate their own.

## First push (commands)
```bash
cd wsf-rankings           # or your renamed folder
git init
git add -A
git status                # sanity-check: no .venv/.cache/logs
git commit -m "OpenFactors: free, transparent stock-ranking tool + honest backtest"
git branch -M main
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```

That's it — you're clear to publish.
