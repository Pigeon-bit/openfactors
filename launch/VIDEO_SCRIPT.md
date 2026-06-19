# Faceless video — script, storyboard & how to make it

**Format:** ~2.5–3 min screen-recording with AI voiceover. No camera, no face.
**Vibe:** calm, honest, a little wry. The opposite of finance-hype.
**Aspect:** 16:9 for YouTube (1920×1080). Also export a 9:16 vertical cut of Scenes 1, 6, 7 for Shorts/Reels/TikTok.

**Final voice: Mark.** The complete ~2-minute narration has already been generated in the Mark voice and is in your Higgsfield media library — download that MP3 and drop it straight onto your timeline; no recording needed. (The full narration text is at the bottom of this doc if you ever want to re-render or tweak a line.)

---

## Storyboard (scene by scene)

| # | Time | On screen (what to record) | On-screen text | Narration |
|---|------|----------------------------|----------------|-----------|
| 1 | 0:00–0:12 | A generic "$199/year" pricing card; then hard-cut to a terminal | **"$200/yr to pick stocks."** | "There's a whole industry that charges you around two hundred dollars a year to rank stocks and tell you what to buy. So I rebuilt one of them — for free — and then tested whether it actually works." |
| 2 | 0:12–0:38 | Slowly scroll a stock-ranking dashboard; cut to SEC EDGAR + a finance API page | **"The data is free. The method is public."** | "Here's the thing nobody tells you: the data these sites run on is completely free. Analyst targets, prices, buybacks, SEC filings — all public. You're not paying for secret data. You're paying for a nice interface around it." |
| 3 | 0:38–1:08 | Your dashboard (`viewer/index.html`): scroll the lenses, click one stock to open the breakdown drawer | **"Rebuilt for $0 · open source"** | "So I rebuilt the whole engine with free data. It ranks the S&P 500 every day, scores each stock zero to one hundred, and — unlike the paid versions — it shows its work. Every weight is written down. No black box." |
| 4 | 1:08–1:28 | Scroll `METHODOLOGY.md` / the weights in `config.py` | **"Down-weighted the weakest signal"** | "I even tried to improve it. The research says analyst price targets barely predict anything — yet that's what these sites lean on most. So I cut it and leaned on signals with real evidence: estimate revisions, momentum, quality, value, buybacks." |
| 5 | 1:28–1:48 | The FIRST equity-curve chart, composite line above SPY | **"+3.6% / year vs the S&P 🎉"** | "And the first backtest looked amazing. My version beat the S&P 500 by three and a half percent a year. If that were real, it'd be worth way more than two hundred bucks." |
| 6 | 1:48–2:20 | Freeze; zoom the phrase "survivorship bias"; then show the corrected universe loading (more tickers) | **"…it wasn't real."** then **"SURVIVORSHIP BIAS"** | "It wasn't real. I'd tested it on today's S&P 500 — a list of survivors. The companies that blew up or got dropped weren't in it. I was secretly only ever buying winners. When I fixed it to use the real index membership for each year…" |
| 7 | 2:20–2:45 | The clean results table: Composite 12.9% vs SPY 14.5% | **"It does NOT beat the index."** | "…the edge vanished. The model didn't beat the index. It trailed it. Which, honestly, is what decades of research predict — most strategies, and most pros, don't beat just buying the index." |
| 8 | 2:45–3:05 | The GitHub repo / README scrolling | **"Free + open source ↓"** then **"Not investment advice"** | "So I'm giving it away — free and open source. It won't make you rich. But it's a great way to learn how this stuff actually works, and to spot the hype. Link's below. Not investment advice — just an honest experiment." |

**Editing notes:** keep cursor moves slow and deliberate; let each chart breathe for ~2 seconds; subtle zoom-ins (Ken Burns) on the tables; low-volume royalty-free lo-fi/ambient track under the voice; big bold captions (most people watch on mute). Cut Scene 5→6 on the beat after "amazing" for the rug-pull.

---

## How to record it (no special software)

1. **Screen capture (macOS):** press `Cmd+Shift+5` → record a window/region at 1920×1080. (Or use **OBS Studio**, free, for cleaner control.) Record ~30–60s of slow b-roll for *each* scene so you have room to trim.
   - Open the dashboard: `python -m http.server 8000` then visit `http://localhost:8000/viewer/`. Browse the lenses and click into a couple of stocks.
   - Open `data/backtest.html` for the charts; open the README and METHODOLOGY on GitHub.
2. **Voiceover (ElevenLabs recommended):** paste the narration below into ElevenLabs.
   - **Model:** their highest-quality multilingual model (not the low-latency "turbo" one — quality matters more than speed here).
   - **Voice:** **Mark** — the full final track is already rendered for you (in your Higgsfield media library).
   - **Settings:** Stability ~50%, Similarity ~80%, Style 0–15%, Speaker Boost on. Lower stability = more natural/varied; raise it if any line sounds erratic.
   - **Tips:** generate paragraph by paragraph so you can re-roll a bad line; the script already spells tricky bits phonetically ("S E C", "S and P five hundred"); add a beat before the rug-pull line ("It wasn't real") with a line break or `<break time="0.6s"/>`.
   - The Maya draft I generated is a fine scratch track to time the edit against if you want to start cutting immediately.
3. **Assemble (free editors):** CapCut, iMovie, or DaVinci Resolve. Lay the voiceover first, then drop screen clips to match each line. Add the on-screen text and a quiet music bed. Export 1080p.
4. **Thumbnail:** the corrected results table with a big "$200/yr tool vs. free index fund" overlay. Honest beats clickbait here.

---

## Narration (full text — this is what's in narration.mp3)

> There's a whole industry that charges you around two hundred dollars a year to rank stocks and tell you what to buy. So I rebuilt one of them, for free — and then tested whether it actually works.
>
> Here's the thing nobody tells you: the data these sites run on is completely free. Analyst targets, prices, buybacks, S-E-C filings — all public. You're not paying for secret data. You're paying for a nice interface around it.
>
> So I rebuilt the whole engine with free data. It ranks the S&P 500 every day, scores each stock zero to one hundred, and — unlike the paid versions — it shows its work. Every weight is written down. No black box.
>
> I even tried to improve it. The research says analyst price targets barely predict anything, yet that's what these sites lean on most. So I cut it, and leaned on signals with real evidence: estimate revisions, momentum, quality, value, and buybacks.
>
> And the first backtest looked amazing. My version beat the S&P 500 by three and a half percent a year. If that were real, it'd be worth way more than two hundred bucks.
>
> It wasn't real. I'd tested it on today's S&P 500 — a list of survivors. The companies that blew up or got dropped weren't in it. I was secretly only ever buying winners. When I fixed it to use the real index membership for each year, the edge vanished.
>
> The model didn't beat the index. It trailed it. Which, honestly, is what decades of research predict: most strategies, and most professionals, don't beat simply buying the index.
>
> So I'm giving it away — free and open source. It won't make you rich, but it's a great way to learn how this stuff actually works, and to spot the hype. Link's below. Not investment advice — just an honest experiment.
