# Launch kit

Everything you need to put this out. The through-line: **lead with honesty, never with hype.** Your differentiator is that you tested the thing and reported a negative result. That earns trust the hype crowd can't buy.

> Golden rules: (1) never imply it makes money or beats the market; (2) always link the repo; (3) keep the "not investment advice" line on everything; (4) don't name the site you cloned.

---

## Sequencing (do it in this order over ~1 week)

1. **GitHub** — push the repo first. It's the destination everything links to. Add the screenshots and make sure the README's honest result is visible without scrolling.
2. **Write-up** — publish the case study on a blog you control (Substack / Medium / dev.to). This is your canonical link.
3. **Reddit + Hacker News** — post to the communities below, linking the write-up (or repo). This is where technical audiences find it.
4. **LinkedIn** — post for the career/credibility audience.
5. **X/Twitter thread** — the bite-size version.
6. **YouTube** — upload the faceless video last, link it back into the write-up.

Space it out; don't blast everything in one hour.

---

## Title / headline options

**Story-driven (blog, YouTube, LinkedIn):**
- "I rebuilt a $200/year stock-picking site for free — then tested whether it actually works"
- "A $200/year stock screener vs. a free index fund: I ran the backtest"
- "How survivorship bias turned my 'market-beating' model into a market-lagging one"

**Technical (Reddit, Hacker News):**
- "Show HN: Open-source, transparent S&P 500 factor ranker (and an honest survivorship-bias-free backtest)"
- "I open-sourced a factor-ranking tool — and the survivorship-free backtest says it doesn't beat SPY"

---

## Where to post (and how each community behaves)

- **r/algotrading** — loves code + honest backtests, *allergic* to hype and to anything that smells like a sales pitch. Your negative, survivorship-aware result is exactly their thing. Lead with methodology and the bias story.
- **r/investing** and **r/Bogleheads** — will *strongly* appreciate "a factor model doesn't beat the index." Frame it as a cautionary/educational tale; emphasize index funds won.
- **r/SecurityAnalysis / r/quant** — more academic; cite the factor research.
- **Hacker News (Show HN)** — post the repo; they reward transparency, clean READMEs, and honest write-ups. Be present in the comments.
- **LinkedIn** — career capital. Frame as "what I learned building and stress-testing a quant tool."
- **Substack/Medium/dev.to** — your canonical long-form home; everything else links here.

Read each sub's rules first; some require flair or restrict self-promo to specific threads.

---

## Ready-to-paste copy

### Reddit / Hacker News self-post

**Title:** Show HN: An open-source, transparent S&P 500 factor ranker — with a survivorship-bias-free backtest that says it *doesn't* beat the index

> I kept seeing sites charge ~$200/yr to "rank stocks Wall Street loves." The inputs are all free public data (Yahoo Finance + SEC EDGAR), so I rebuilt the whole engine for $0 — transparent scoring, weights published in a config file, a local dashboard, 11 ranking "lenses."
>
> Then I did the part those sites don't: a proper backtest. My first run showed +3.6%/yr over the S&P 500… which turned out to be **survivorship bias** (I'd tested on *today's* index — a list of winners). Once I reconstructed point-in-time membership and fixed the delisting handling, the edge vanished: the composite returned ~12.9%/yr vs SPY's ~14.5%, with a worse Sharpe. It trails the index.
>
> Posting it because the honest negative result seems more useful than another hyped screener. Everything's open source — methodology, the backtest, and a writeup of how the bias fooled me. Would genuinely love people to poke holes in it.
>
> Repo: [link] · Writeup: [link]
>
> *Not investment advice — educational project.*

### LinkedIn post

> I spent a weekend rebuilding a $200/year stock-ranking product for free — and the most valuable thing I found was a result that says "don't bother."
>
> The inputs these tools use (analyst targets, prices, buybacks, SEC filings) are all free and public. So I rebuilt the engine, then backtested it honestly. My first version looked like it beat the S&P 500 by 3.6%/year. It didn't — that was survivorship bias from testing on today's index. Corrected, the model *trailed* the index.
>
> Three takeaways I'll keep:
> • Survivorship bias quietly ruins most amateur backtests.
> • Transparency > black boxes — I published every weight.
> • "It doesn't beat the index" is the honest answer most products hide.
>
> It's open source (link in comments). Not investment advice — just an experiment I learned a ton from.
>
> #investing #quant #datascience #opensource

### X / Twitter thread

1/ I rebuilt a $200/yr stock-picking site for free — then tested whether it actually works. It doesn't. Here's the story 🧵
2/ These sites rank stocks using analyst targets, prices, buybacks, SEC data. All of that is free and public. You're paying for the interface, not an edge.
3/ So I rebuilt the engine for $0: transparent 0–100 scores, published weights, a dashboard, 11 ranking views. Then I backtested it.
4/ First result: +3.6%/yr over the S&P 500 🎉 … which was too good to be true.
5/ It was survivorship bias. I'd tested on *today's* S&P 500 — only the survivors. The blowups and dropouts weren't in my test. I was cheating without realizing it.
6/ Fixed it to use the real index membership each year. The edge vanished: ~12.9%/yr vs SPY's ~14.5%. It trails the index — exactly what the research predicts.
7/ Open-sourcing the whole thing, including how the bias fooled me. Free. Not investment advice. Repo + writeup 👇

---

## Assets checklist before you post

- [ ] Repo pushed, README renders, honest result visible up top
- [ ] 2–3 screenshots (dashboard, a stock breakdown, the corrected backtest chart) in the README
- [ ] Case study published; repo links to it and vice-versa
- [ ] Video uploaded (unlisted first to proof it), linked from the writeup
- [ ] Disclaimer present on repo, writeup, video description
- [ ] You've replaced "OpenFactors" with your final project name everywhere (optional)
