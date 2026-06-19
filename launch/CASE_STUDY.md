# I rebuilt a $200/year stock-picking site for free — then tested whether it actually works

*A weekend project that turned into a lesson about survivorship bias, hype, and why "it doesn't beat the index" is the most useful sentence in investing.*

---

There's a whole genre of websites that will, for somewhere around $200 a year, rank stocks for you and tell you which ones Wall Street "loves." Clean dashboards, confident scores, daily updates. I went down a rabbit hole with one of them and came out the other side having learned more about investing than any of those subscriptions would have taught me — by building my own version for $0 and then doing the one thing these sites never do to themselves: **checking whether the method actually beats just buying an index fund.**

It doesn't. And that turned out to be the most valuable result of the whole project.

Here's the story.

## What you're actually paying for

When you pull one of these stock-rankers apart, the engine is usually simple: once a day, a script ranks a few hundred stocks by some blend of signals and publishes the list. The signals are things like analyst price targets, price trends, and share buybacks — and every single one of those inputs is **free, public data.** Analyst targets and prices come from free finance APIs. Buybacks and institutional holdings come straight from SEC filings, which are free by law.

So the subscription isn't buying you secret data or a secret formula. It's buying you a nice interface and the convenience of not doing it yourself. Which is a perfectly fine thing to sell — but it reframes the question. If the data is free and the method is public, the only thing worth paying for is whether the rankings *actually work.* Nobody seems to test that. So I did.

## The rebuild

I rebuilt the whole pipeline using only free sources — Yahoo Finance for prices and analyst data, SEC EDGAR for filings. It screens the S&P 500 every day, scores each stock 0–100, and sorts them into views like "highest upside," "steady climbers," "quality compounders," and "aggressive buybacks." There's a little dashboard to browse it all and, importantly, to see *why* each stock scored the way it did. No black box: the weights are written down in a config file you can read.

I also tried to *improve* on the original. The research literature is fairly damning about analyst price targets — they're systematically too optimistic and only weakly predict returns — yet that's exactly what these sites lean on hardest (often 40% of the score). So I down-weighted it to almost nothing and leaned instead on signals with stronger academic support: earnings-estimate revisions, price momentum, quality (profitability and balance-sheet strength), value, and net buybacks.

It felt good. It looked legit. And then I backtested it.

## The trap I almost fell into

The first backtest was exciting. My improved "composite" beat the S&P 500 by about **3.6% a year** over 2010–2026. That's enormous. If it were real, it would be worth a lot more than $200 a year.

It wasn't real. It was **survivorship bias.**

Here's the trap, and it's so easy to fall into that most amateur backtests are quietly ruined by it. I had built my historical test using *today's* S&P 500 list. But the S&P 500 of today is a roster of *survivors* — the companies that grew, thrived, and stayed in the index. The ones that blew up, got acquired at fire-sale prices, or quietly faded out aren't on today's list, so my backtest never "bought" them. I was effectively testing a strategy with the cheat code of already knowing which companies would still be standing in 2026.

Once I rebuilt the test to use the *actual* index membership on each historical date — including all the companies that later fell out — the "edge" evaporated:

| Strategy | Annual return | Risk-adjusted (Sharpe) | Worst drawdown |
|---|---:|---:|---:|
| **Just buying the S&P 500** | **14.5%** | **1.01** | −23.9% |
| My "improved" composite | 12.9% | 0.95 | −19.5% |

The model didn't beat the index. It *trailed* it — on raw return and on risk-adjusted return. Its only consolation prize was a slightly gentler worst-case drop. The entire "+3.6% edge" had been the illusion of only ever holding winners.

(There was a second, humbler bug along the way: when you include companies that later delisted, their messy price data can manufacture impossible returns and corrupt the whole test. Fixing that was its own small adventure. Free financial data is wonderful and also a minefield.)

## Why a negative result is the point

I could have stopped at the first chart, screenshotted the "+3.6%," and launched a subscription. Plenty of people do exactly that. But the honest result is the useful one, and it lines up with what decades of research already say: **most strategies — and most professional fund managers — don't beat a low-cost index fund after costs.** A homemade factor model run by one person is not the exception.

That's not a sad ending. It's a clarifying one. It means:

- **The expensive subscription isn't buying you an edge** — it's buying you a UI for free data, wrapped around a method that probably doesn't beat the index either (they just don't show you the survivorship-free backtest).
- **Survivorship bias is everywhere.** Any "look how this strategy would have done!" chart that uses today's stock list is suspect. Always ask what universe it was tested on.
- **Boring wins.** The thing that quietly beat my clever multi-factor model was buying the whole index and doing nothing.

## So what's it good for?

The tool is still genuinely useful — just not as a money printer. It's a fast, transparent way to *organize research* and *learn how factor investing actually works*: what momentum and quality and value mean, why analyst targets are weak, how scores are built. It surfaces ideas to investigate, not commands to follow. And unlike the paid versions, it shows its work and admits what it can't do.

So I'm giving it away. It's free and open source — fork it, read the methodology, run the backtest yourself, and break my assumptions. If you find a version that genuinely beats the index survivorship-free, I'd love to see it (and so would every quant fund on earth).

**→ [link to the repo]**

---

*Not investment advice. This is an educational project. It doesn't predict prices or recommend trades, and nothing here is a recommendation to buy or sell anything. Markets involve risk, including loss of principal. I'm not a financial advisor — do your own research.*
