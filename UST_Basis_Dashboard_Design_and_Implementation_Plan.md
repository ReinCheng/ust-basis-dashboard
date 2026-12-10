# UST Cash-Futures Basis Dashboard: Design and Implementation Plan

Dec 9, 2026 · Renjun Cheng

## Summary

The dashboard ranks, for every Treasury futures contract, the best basis trade available now. Beside each trade it shows the P&L that is locked, the P&L that is expected, and the loss under stress, all after financing, balance-sheet and execution cost.

- **What it tells you.** For each contract and expiry: buy the basis, sell the basis, roll, or stay out. It names the CUSIP, the number of contracts, the financing (term or overnight), the exit, and the largest sensible size.
- **What can be locked.** No screen can guarantee a profit. One thing can be locked: a bought basis financed with term repo to the delivery date has a P&L floor at delivery. The repo desk quotes a firm term rate for every CUSIP, so the dashboard labels such a trade LOCKED when the floor is positive after costs.
- **Why the floor is not the whole story.** The floor is paid only if the position survives until delivery. Futures losses are paid in cash every day, and margin can be raised. The dashboard shows the cash needed to survive stress next to every locked profit.
- **Three labels.** LOCKED: positive floor with firm term funding. EXPECTED: positive on average but exposed to funding, basis moves, or a change of cheapest-to-deliver. NO TRADE: edge below cost, or a data or risk gate failed.
- **Where the edge goes.** In test case A a locked edge of 21 bp a year earns $63,379 on $100 million. Reference charges for a mid-sized bank desk take $50,981 of it, and the balance-sheet charge is nine-tenths of that. The desk's real charge is the most important missing number.
- **Three views of risk.** Hold-to-delivery arithmetic, a statistical distribution of mark-to-market P&L, and named stress scenarios. They answer different questions and are never added together.
- **How it gets built.** The dashboard is built and run inside the firm. Claude Opus 5.5 writes the code there from this plan, in eight work packages. Each package has exact formulas, test values and a gate the desk signs.

The two research reports in the folder supply most of the formulas. This plan keeps their sound parts, drops what a first version does not need, and adds the decision rules that turn analytics into a trade recommendation.

## Desk facts and assumptions

The desk confirmed eight points on 9 December 2026. Two sets of numbers are assumed, and three points stay open.

| Topic | Status | What the plan does with it |
| --- | --- | --- |
| Term repo to the delivery date, per CUSIP | Confirmed: firm rates from the repo desk | A bought basis can be labelled LOCKED; the trader reconfirms the rate before trading |
| Repo data | Confirmed: every CUSIP plus general collateral, one print a day at the prior close | Funding numbers refresh daily and show their date; no intraday repo model |
| SOFR futures | Confirmed: tradable | Hedge for overnight-funded trades |
| Sold basis | Confirmed: in scope | Both sides are candidates; a sold basis is never LOCKED |
| Basis packages and physical delivery | Confirmed in principle | Delivery is an exit route; operations are checked before the first delivery |
| History | Confirmed for 2025; 2019 and 2020 uncertain | April 2025 is replayed from desk data; 2019 and 2020 run as written shocks |
| Platform | Confirmed: runs inside the firm, built there with Claude Opus 5.5 | The plan is a build specification with tests |
| IRR and net basis | Confirmed: the desk's own numbers must match Bloomberg | Exact formulas and test values; matching Bloomberg is an acceptance test |
| Funding terms | Assumed: reference values for a mid-sized bank | Config defaults, listed under Reference parameters |
| Budgets and limits | Assumed: the same reference | Config defaults, replaced before go-live |
| Options on Treasury futures | Open: probably allowed, not confirmed | Not used in version 1 |
| Clearing and cross-margining | Open | The margin model is a config switch; the default takes no cross-margin offset |
| Repo file layout | Open: exact end dates and tenors | Work package 0 maps it |

## The trade

A basis trade pairs a deliverable Treasury with its futures contract. It earns the gap between the financing rate implied by the futures price and the rate actually paid in repo.

### The terms

| Term | Definition | Why it matters |
| --- | --- | --- |
| Gross basis | Clean cash price minus futures price times conversion factor | Quoted in 32nds; the raw spread |
| Carry | Coupon income minus financing cost to the delivery date | Known in advance only if repo is locked |
| Net basis | Gross basis minus carry | The bond with the lowest net basis tends to be cheapest to deliver |
| Implied repo rate (IRR) | Return from buying the bond, selling the futures and delivering the bond | The bond with the highest IRR is generally cheapest to deliver |
| Cheapest to deliver (CTD) | The bond the futures short will rationally deliver | The futures contract trades like this bond |
| Delivery options | The short chooses which bond and which day to deliver | Fairly priced, they make the CTD's net basis positive |

Definitions follow CME's lessons on [the basis](https://www.cmegroup.com/education/courses/introduction-to-treasuries/the-basics-of-treasuries-basis) and [the CTD](https://www.cmegroup.com/education/courses/introduction-to-treasuries/get-to-know-treasuries-ctd).

```latex
\begin{aligned}
\text{Gross basis} &= P - CF \times F \\
\text{IRR} &= \frac{CF \times F + AI_D + C - X_0}{X_0\,T - C\,T_C} \\
\text{Net basis} &= \text{Gross basis} - \text{Carry} = \left(X_0\,T - C\,T_C\right)\left(r - \text{IRR}\right)
\end{aligned}
```

P is the clean price and X0 the dirty price paid. F is the futures price, CF the conversion factor, AI\_D the accrued interest at delivery. C is any coupon received before delivery. T and T\_C are days over 360 from settlement and from the coupon date to delivery. r is the term repo rate.

### Two directions

|  | Long basis | Short basis |
| --- | --- | --- |
| Position | Buy the bond, finance it in repo, sell futures | Sell the bond, lend cash in reverse repo, buy futures |
| Earns | IRR minus the repo rate paid | The net basis, if the bond stays CTD |
| Delivery options | Owns them | Is short them |
| P&L floor at delivery | Yes, with term repo | No |
| Main dangers | Funding cost and cash calls before delivery | CTD switch, the bond turning special, a squeeze |

### Why a long basis with term repo has a floor

The short chooses what to deliver, so at delivery no deliverable bond has a negative basis. A long-basis holder can always deliver the bond it owns. The worst case is that this bond is still CTD, and the P&L is then exactly the net basis locked at entry, with the sign flipped. If another bond becomes CTD, the position is worth more.

The floor fails only when the position cannot be held to delivery: repo that was not truly locked, a cash call that cannot be met, or an operational failure in the delivery process.

### Worked example (hypothetical numbers)

Buy $100 million face at a dirty price of 99.40 and sell 900 futures at 110.00. The conversion factor is 0.90, accrued interest at delivery is 1.325, and delivery is 90 days away with no coupon in between. The futures sale locks delivery proceeds of 0.90 x 110 + 1.325 = 100.325 per 100 face, an implied repo rate of 3.72%.

| Financing rate over the 90 days | Repo interest (USD) | Net P&L (USD) |
| --- | --- | --- |
| 3.20% term, locked | 795,200 | +129,800 |
| 3.45% | 857,325 | +67,675 |
| 3.72%, equal to the IRR | 925,000 | 0 |
| 4.00% | 994,000 | -69,000 |

The locked profit is 13 bp of face. A funding rate 50 bp higher for the full 90 days costs $124,250, nearly all of it. The example comes from the model specification in the folder; the arithmetic was re-checked.

### Size of the edge and of the noise

- **Monthly noise is as large as a quarter's profit.** The Dallas Fed puts monthly net-basis volatility at about 3 ticks across the six major contracts, roughly 10 bp of notional. On $100 million that is $93,750. An adverse move that large happens about one month in three ([Dallas Fed, July 2025](https://www.dallasfed.org/research/economics/2025/0715)).
- **Funding is the same order of magnitude.** The same article equates a 40 to 50 bp rise in repo over three months with a 3-tick move in the basis.
- **The edge comes and goes.** Estimates of the trade's size have edged lower. The Dallas Fed points to a narrowing of the basis in long-maturity contracts as bond yields moved close to 6%, then a widening when volatility rose from early September 2026 ([Dallas Fed, October 2026](https://www.dallasfed.org/research/economics/2026/1016)). Many rows will read NO TRADE at times, and that is useful information.
- **The trade is crowded.** The Fed estimates hedge fund basis positions at about $830 billion as of September 2025, 35% of their long Treasury exposure ([FEDS Note, June 2026](https://www.federalreserve.gov/econres/notes/feds-notes/decomposing-hedge-funds-u-s-treasury-exposures-20260622.html)). Exits are crowded too.

The edge is payment for lending balance sheet and bearing funding risk. It is small per dollar, so cost, financing and survival decide the result.

## What the dashboard answers

Each row of the main board is one contract and expiry. It answers the eight questions a trader asks before putting on a basis trade.

| Question | What the board shows | Produced by |
| --- | --- | --- |
| Which bond? | The CTD, the runner-up, and how far yields must move for a switch | Pricing engine |
| Which side? | Buy basis, sell basis, roll, or stay out, with a LOCKED / EXPECTED / NO TRADE label and a one-line reason | Recommender |
| How do I fund it? | Term repo to delivery at the repo desk's rate, or overnight; the break-even repo rate | Funding engine |
| How much is locked? | Floor P&L in dollars at the proposed size | Ledger |
| How much is expected? | Mean P&L including delivery-option value and expected funding | Option model and simulation |
| What can go wrong? | 5th-percentile P&L over one month, expected shortfall, and the worst named stress | Risk engine |
| How much cash to survive? | Peak cash need under stress: variation margin, a margin hike, a haircut increase | Liquidity ledger |
| How big, and how do I get out? | Largest size that passes the cost, liquidity and limit gates; exit route and key dates | Recommender |

Rows cover the six major contracts first: 2-Year, 5-Year, 10-Year, Ultra 10-Year, Bond and Ultra Bond, each in the front and the next expiry. The 3-Year and 20-Year contracts can be added once the six are validated. The December 2026 contracts are already inside their delivery month, so March 2027 is the row for new trades.

*[Diagram: system architecture · 5 inputs, 4 engines, 6 screens. See the PDF version.]*

The risk engine calls the pricing engine and the ledger on every simulated path. A stress number and a live P&L number are therefore computed the same way.

## Data inputs

The engines read nine canonical tables. Adapters map the firm's feeds to these tables, so no engine knows a source system.

### Feeds

| Feed | Status | Refresh | Must contain |
| --- | --- | --- | --- |
| Cash Treasury prices and yields | On hand | Intraday | Bid, ask and size for every deliverable CUSIP, not only on-the-runs; timestamps |
| Treasury futures Level 2 | On hand | Intraday | Outright and calendar-spread books; official settlement prices; open interest |
| Repo rates | On hand, firm, from the repo desk | Daily, prior close | Term rate to delivery, overnight rate and general collateral for every deliverable CUSIP |
| Treasury curve | On hand | Intraday or daily | Fitting method; point-in-time history |
| Swap and SOFR OIS curve | On hand | Intraday or daily | Meeting-date detail at the front end |
| SOFR futures | On hand | Intraday | One-Month and Three-Month contracts |
| CME reference data | To source | Daily | Deliverable lists, conversion factors, delivery calendar, margins, position limits |
| Security master | To confirm | Daily | Coupon, maturity, dated date, issue date, amount outstanding |
| Implied rate volatility | To confirm | Daily | Swaption or futures-option quotes, used as a model input only |
| Internal tables | Internal | On change | Cost table, positions, parameters, limits |

### Canonical tables

| Table | One row per | Main fields |
| --- | --- | --- |
| `security_master` | CUSIP | Coupon, maturity, dated date, issue date, original term, amount outstanding |
| `contract_calendar` | Contract and expiry | First day of delivery month, first intention day, first delivery day, last trading day, last delivery day |
| `deliverable_basket` | Contract, expiry, CUSIP and date | Conversion factor; source (CME list or computed) |
| `cash_quote` | Timestamp and CUSIP | Bid, ask, sizes, yields |
| `futures_book` | Timestamp, contract and expiry | Bid and ask by level with sizes; last, settlement, volume, open interest |
| `repo_quote` | Date and CUSIP | Term rate and its end date, overnight rate, general collateral rate, firm flag, time confirmed |
| `curve` | Timestamp and curve | Tenor points and rates |
| `reference_params` | Key and effective date | Margins, haircut, charges, limits |
| `positions` | Trade | CUSIP, face, contracts, entry prices, repo terms, exit plan |

### Four data rules

1. **Same timestamp for both legs.** Cash and futures are snapped together. End-of-day history pairs the futures settlement with cash prices taken at that moment, never with a later cash close. Mismatched closes create basis moves that never existed.
2. **Point in time.** Every snapshot stores what was known then: the basket, the conversion factors, the repo quote and its date. History is never rebuilt with today's revisions.
3. **Official tables beat hard-coded rules.** CME's own pages describe the 10-Year basket two ways: an older [contract lesson](https://www.cmegroup.com/education/courses/introduction-to-treasuries/understand-treasuries-contract-specifications) says 6.5 to 10 years remaining, the 2024 [conversion-factor article](https://www.cmegroup.com/articles/2024/calculating-us-treasury-futures-conversion-factors.html) says 6.5 to less than 8 years. The engine reads the published deliverable list for each contract month.
4. **Repo is a prior-close number.** Cash and futures move during the day; the repo rate does not. Every funding-dependent number shows the repo date. Before trading, the trader asks the repo desk to reconfirm the rate and enters it, and the ticket recomputes.

## Calculation specification

Every number on the contract board comes from the formulas in this section. Seven CME examples and three dated test cases give exact expected values. The build reproduces them before anything else.

### Conventions

| Item | Convention |
| --- | --- |
| Prices | Decimal points per 100 face inside the engine; 32nds only on screen |
| Cash settlement | Trade date plus one business day |
| Accrued interest | Actual/actual within the coupon period; semi-annual coupons; a month-end maturity pays on month-ends |
| Coupon on a non-business day | Paid on the next business day; accrued interest still uses the nominal dates |
| Repo and IRR | Simple interest, actual/360 |
| Delivery date | Every business day from the first to the last delivery day is computed; the headline uses the last delivery day |
| Rounding | None inside the engine; conversion factors to four decimals, as CME publishes them |

### Contract terms

| Contract | Code | Face per contract | Minimum tick | Tick value | Last trading day | Last delivery day |
| --- | --- | --- | --- | --- | --- | --- |
| 2-Year | ZT | $200,000 | 1/8 of 1/32 | $7.8125 | Last business day of the contract month | Third business day after that |
| 5-Year | ZF | $100,000 | 1/4 of 1/32 | $7.8125 | Last business day of the contract month | Third business day after that |
| 10-Year | ZN | $100,000 | 1/2 of 1/32 | $15.625 | Seven business days before the last business day | Last business day of the contract month |
| Ultra 10-Year | TN | $100,000 | 1/2 of 1/32 | $15.625 | As the 10-Year | As the 10-Year |
| Bond | ZB | $100,000 | 1/32 | $31.25 | As the 10-Year | As the 10-Year |
| Ultra Bond | UB | $100,000 | 1/32 | $31.25 | As the 10-Year | As the 10-Year |

Terms follow CME's [contract specifications lesson](https://www.cmegroup.com/education/courses/introduction-to-treasuries/understand-treasuries-contract-specifications). First intention day is two business days before the first business day of the delivery month. Delivery takes three days: intention, notice and delivery ([CME](https://www.cmegroup.com/education/courses/introduction-to-treasuries/learn-about-the-treasuries-delivery-process.html)). In production the dates are read from CME's calendar, and these rules are the cross-check.

### Conversion factor

```latex
\begin{aligned}
\text{factor} &= a\left[\frac{\text{coupon}}{2} + c + d\right] - b \\
a &= \frac{1}{1.03^{\,v/6}}, \qquad b = \frac{\text{coupon}}{2}\times\frac{6 - v}{6} \\
c &= \begin{cases} 1.03^{-2n} & z < 7 \\ 1.03^{-(2n+1)} & z \ge 7 \end{cases}, \qquad d = \frac{\text{coupon}}{0.06}\,(1 - c) \\
v &= \begin{cases} z & z < 7 \\ 3 & z \ge 7 \text{ for ZN, TN, ZB, UB} \\ z - 6 & z \ge 7 \text{ for ZT, ZF} \end{cases}
\end{aligned}
```

n is the number of whole years from the first day of the delivery month to maturity. z is the number of whole months left after those years. It is rounded down to 0, 3, 6 or 9 for ZN, TN, ZB and UB, and not rounded for ZT and ZF. Coupon is the annual coupon in decimals. The factor is rounded to four decimals.

CME's own examples are the first unit tests ([conversion-factor article](https://www.cmegroup.com/articles/2024/calculating-us-treasury-futures-conversion-factors.html)). The formula above reproduces all seven; this was checked in code.

| Contract | Security | Delivery month | n | z | Factor |
| --- | --- | --- | --- | --- | --- |
| ZT | 5% of 30 Sep 2025 | Dec 2023 | 1 | 9 | 0.9835 |
| 3-Year | 4.625% of 15 Nov 2026 | Dec 2023 | 2 | 11 | 0.9637 |
| ZF | 3.625% of 31 May 2028 | Mar 2024 | 4 | 2 | 0.9135 |
| ZN | 4.125% of 31 Aug 2030 | Dec 2023 | 6 | 6 | 0.9003 |
| TN | 4.5% of 15 Nov 2033 | Dec 2023 | 9 | 9 | 0.8904 |
| ZB | 4.5% of 15 Aug 2039 | Mar 2024 | 15 | 3 | 0.8514 |
| UB | 2.375% of 15 Nov 2049 | Dec 2023 | 25 | 9 | 0.5276 |

The 3-Year contract rounds like ZT and ZF. In production the factor is read from CME's table, and the formula is the cross-check.

### Accrued interest and invoice

```latex
\begin{aligned}
AI(t) &= \frac{\text{cpn}}{2}\times\frac{t - t_{\text{prev}}}{t_{\text{next}} - t_{\text{prev}}} \\
\text{Invoice per 100 face} &= CF \times F + AI(D)
\end{aligned}
```

cpn is the annual coupon per 100 face. The two dates around t are the previous and next coupon dates, and both day counts are actual days. F is the futures settlement price on the intention day. For a delivery after the last trading day, F is the settlement price of the last trading day. The amount per contract is the invoice per 100 face times 1,000, or times 2,000 for the 2-Year.

### Basis measures for one bond and one delivery date

```latex
\begin{aligned}
X_0 &= P + AI(S), \qquad A = X_0\,T - \sum_k C_k\,T_k \\
\text{Gross basis} &= P - CF \times F \\
\text{IRR} &= \frac{CF \times F + AI(D) + \sum_k C_k - X_0}{A} \\
\text{Carry} &= AI(D) - AI(S) + \sum_k C_k - r\,A \\
\text{Net basis} &= \text{Gross basis} - \text{Carry} = A\,(r - \text{IRR}) \\
\text{Forward price} &= X_0\,(1 + r\,T) - \sum_k C_k\,(1 + r\,T_k) - AI(D) \\
\text{Net basis} &= \text{Forward price} - CF \times F
\end{aligned}
```

P is the clean price, S the cash settlement date and D the delivery date. T is the days from S to D over 360. Each coupon paid after S and on or before D is a C with its own T: the days from its payment date to D over 360. r is the term repo rate to D. A is the money invested, weighted by time.

A buyer of the basis pays the cash offer and sells at the futures bid. A seller uses the cash bid and the futures offer. The cheapest-to-deliver is the bond with the highest IRR on the headline delivery date.

### Position, locked P&L and charges

```latex
\begin{aligned}
a &= \frac{Q}{100}, \qquad N = \operatorname{round}\left(\frac{Q \times CF}{\text{face per contract}}\right) \\
\text{Locked P\&L} &= -\,a \times \text{Net basis} - \text{charges} - \text{fees} \\
\text{P\&L per 1 bp of repo} &= a \times A \times 0.0001 \\
\text{Charges} &= a\,X_0\,T\,(h\,s + \beta) + M\,s\,T \\
\text{Break-even repo} &= \text{IRR} - \frac{\text{charges} + \text{fees}}{a \times A}
\end{aligned}
```

Q is the face amount and N the number of contracts sold. h is the repo haircut, s the internal funding spread on cash tied up, and the Greek beta the balance-sheet charge; all three are annual rates from config. M is the initial margin posted in dollars.

A sold basis flips every sign. The seller lends cash at the reverse-repo rate for that CUSIP, which is lower when the bond is special. It earns the net basis only if its bond is the one delivered, on the date assumed. The futures short decides both, so a sold basis has no floor.

### Three dated test cases

Prices are hypothetical. Dates, day counts and factors are exact. The trade date is 9 December 2026, cash settles on 10 December 2026, the contracts are March 2027, and the term repo rate is 3.70%.

| Field | Case A | Case B | Case C |
| --- | --- | --- | --- |
| What it tests | No coupon before delivery | A coupon before delivery | Month rounding with z of 7 or more |
| Contract | ZN | ZF | ZF |
| Security | 4.000% of 30 Nov 2033 | 3.875% of 30 Jun 2031 | 3.750% of 30 Nov 2031 |
| Delivery date | 31 Mar 2027 | 5 Apr 2027 | 5 Apr 2027 |
| Days, settlement to delivery | 111 | 116 | 116 |
| n, z, v | 6, 6, 6 | 4, 3, 3 | 4, 8, 2 |
| Conversion factor | 0.8937 | 0.9212 | 0.9095 |
| Clean price | 99.500000 | 99.890625 | 99.250000 |
| Futures price | 111.312500 | 108.429688 | 108.429688 |
| Accrued at settlement | 0.109890 (10 of 182 days) | 1.716372 (163 of 184 days) | 0.103022 (10 of 182 days) |
| Accrued at delivery | 1.329670 (121 of 182 days) | 1.016920 (95 of 181 days) | 1.298077 (126 of 182 days) |
| Coupon before delivery | None | 1.9375 on 31 Dec 2026, 95 days before delivery | None |
| Dirty price | 99.609890 | 101.606997 | 99.353022 |
| Invoice per 100 face | 100.809652 | 100.902348 | 99.914878 |
| Gross basis, 32nds | 0.6406 | 0.1663 | 20.2624 |
| Carry, 32nds | 2.6687 | 1.4587 | 0.3375 |
| Net basis, 32nds | -2.0281 | -1.2924 | 19.9249 |
| IRR | 3.9064% | 3.8253% | 1.7550% |
| Forward clean price | 99.416603 | 99.845041 | 99.239454 |
| Yield, street convention | 4.0830% | 3.9010% | 3.9173% |
| DV01 per $100 million face | $59,978 | $41,361 | $44,593 |

The two ZF futures prices are 108-13 3/4 in 32nds. In every case the two net-basis formulas agree to twelve decimals.

### Case A as a position

| Item | Value |
| --- | --- |
| Face bought | $100,000,000 |
| Contracts sold | 894 (893.7 before rounding) |
| Cash paid for the bond | $99,609,890 |
| Delivery proceeds at the conversion-factor ratio | $100,809,652 |
| Repo interest at 3.70% for 111 days | $1,136,383 |
| Locked P&L before charges | +$63,379, a locked edge of 20.6 bp a year |
| P&L per 1 bp of term repo | $3,071 |
| Locked P&L at 3.80%, 3.90%, 4.00% and 4.20% repo | +$32,666, +$1,953, -$28,761, -$90,187 |
| Variation margin on a 50 bp rally | About $3.0 million in one day |

The ledger must reproduce these figures to the dollar. Whole-contract rounding leaves a small residual, which the ledger carries as the tail.

### Matching Bloomberg

The desk's IRR and net basis must equal the Bloomberg figures. A difference comes from inputs, not formulas. Six settings are aligned before comparing: trade and settlement date, cash price side, futures price, delivery date, repo rate, and the payment date of a coupon that falls on a holiday. The acceptance test compares every basket bond on five days and passes at 0.1 bp of IRR and 0.1 of a 32nd of net basis.

## Pricing engine

The pricing engine computes exact basis measures for every deliverable bond. It then values the delivery option to say whether the futures are rich or cheap.

### Five layers

| Layer | Output | Method | Refresh |
| --- | --- | --- | --- |
| 1. Rules | Basket, conversion factors, accrued interest, invoice amount, key dates | CME tables; the formula re-implemented as a cross-check | Daily |
| 2. Basis arithmetic | Gross basis, carry, net basis and IRR for each legal delivery date, at executable prices | Exact formulas | Every tick |
| 3. CTD map | CTD today, CTD under shifts in yield level and curve slope, distance to a switch in bp | Full repricing on a grid | Seconds |
| 4. Delivery-option value | Fair futures price, futures richness in ticks, option-adjusted net basis | Two-factor model, numerical integration | Seconds |
| 5. Futures risk | Option-adjusted DV01 and key-rate DV01 of each contract | Bump and reprice through layer 4 | Seconds |

### Executable prices, not mids

Layer 2 prices each leg where it can trade at the proposed size. Buying the basis uses the cash offer and the futures bid; selling uses the opposite sides. The futures price comes from walking the Level 2 book for the required number of contracts. Everything downstream inherits these prices, so cost is never deducted twice.

### The delivery-option model

Version 1 uses a two-factor model of yield level and curve slope, evaluated on the delivery date.

1. Draw joint shocks to level and slope between now and delivery.
2. Reprice every bond in the basket under each shock. Each bond keeps today's spread to the curve plus a small idiosyncratic term.
3. In each scenario the short delivers the bond with the lowest price divided by conversion factor.
4. The fair futures price is the average of that minimum across scenarios.

```latex
\begin{aligned}
F^{\text{fair}} &= \mathbb{E}\left[\min_i \frac{P_i(D)}{CF_i}\right], \qquad \mathbb{E}\left[P_i(D)\right] = P_i^{\text{fwd}} \\
\text{Futures richness} &= F^{\text{mkt}} - F^{\text{fair}} \\
\text{Option-adjusted net basis}_i &= -\,CF_i \times \text{Futures richness}
\end{aligned}
```

Positive richness means futures are expensive against the basket, so buying the basis has positive expected value. Negative richness favours selling the basis, which has no floor.

- **Integration, not Monte Carlo.** Two factors are integrated on a fixed grid. The result is repeatable and takes milliseconds, so the risk engine can call it thousands of times.
- **Calibration.** Each bond's expected delivery price is forced to equal its forward price at the actual repo rate. The model therefore starts from market prices; only volatility and correlation are assumptions.
- **Two volatilities.** Richness is shown under realised volatility and under implied volatility. A trade that looks good under only one of them is flagged.
- **End-of-month window.** After the last trading day the invoice price is fixed, but the short still chooses the bond. The 10-Year and bond contracts stop trading seven business days before month-end and deliver until the last business day ([CME](https://www.cmegroup.com/education/courses/introduction-to-treasuries/learn-about-the-treasuries-delivery-process.html)). The model adds that window's variance.
- **Not modelled in version 1.** The afternoon wildcard and the early-delivery timing option. The board marks them NOT MODELLED; it never shows them as zero.
- **Challenger for later.** The working paper in the folder proposes a G2++ model with least-squares Monte Carlo. It becomes a challenger only if version 1's error on the Bond and Ultra Bond contracts is material in backtest.

The option matters most at the long end today. The Dallas Fed describes the long-end delivery option as "now close to being at-the-money" with vega "likely close to its maximum" ([October 2026](https://www.dallasfed.org/research/economics/2026/1016)). A raw IRR screen misleads there. Short-maturity baskets are narrow, so layer 2 is usually most of the answer for the 2-Year and 5-Year.

### Hedge ratios

| Hedge | Futures sold against the bond | Use when |
| --- | --- | --- |
| Conversion factor | Face x CF / contract size | Holding to delivery; this ratio locks the floor |
| Tailed conversion factor | The above x discount factor to delivery | Same, corrected for daily cash settlement of futures |
| Option-adjusted DV01 | Bond DV01 / contract option-adjusted DV01 | Trading the mark-to-market before delivery, or the CTD is uncertain |

CME's simple version sets the contract's DV01 to the CTD's DV01 divided by its conversion factor ([CME hedging lesson](https://www.cmegroup.com/education/courses/introduction-to-treasuries/treasuries-hedging-and-risk-management)). Layer 5 replaces that with a probability-weighted figure when more than one bond may be delivered.

## Trade recommendation

A candidate is a contract, a bond, a side, a funding choice and an exit. For each contract the board shows the best candidate that passes every gate.

### Candidates

| Choice | Options considered |
| --- | --- |
| Bond | The CTD and every bond within a few ticks of it |
| Side | Buy the basis; sell the basis |
| Funding | Term repo to delivery at the repo desk's firm rate; overnight, rolled; overnight hedged with SOFR futures |
| Hedge ratio | Tailed conversion factor for delivery; option-adjusted DV01 for mark-to-market trades |
| Exit | Deliver; unwind before first intention day; roll into the next contract |

### Edge

```latex
\begin{aligned}
\text{Locked edge} &= \text{IRR}^{\text{exec}} - r^{\text{term}} \\
\text{Locked P\&L} &= -\tfrac{Q}{100} \times \text{Net basis}^{\text{exec}} - \text{fees} \\
\text{Expected P\&L, buy basis} &= \tfrac{Q}{100} \times CF \times \text{Futures richness} - \text{fees} \\
\text{Expected P\&L, sell basis} &= -\tfrac{Q}{100} \times CF \times \text{Futures richness} - \text{fees}
\end{aligned}
```

Q is the face amount. Fees here include the funding and balance-sheet charges set out in the calculation section. For a bought basis, expected P&L equals locked P&L plus the model value of the delivery options the position owns. With overnight funding the term rate is replaced by the expected average overnight rate, and nothing is locked. The expected figure assumes the position is unwound, not delivered, when its bond is no longer CTD.

*[Diagram: decision flow · 5 checks, 3 outcomes. See the PDF version.]*

Only the fourth check separates LOCKED from EXPECTED. It needs a firm term repo rate, which the repo desk supplies for every CUSIP.

### Gates, in order

1. **Data.** Both legs fresh and synchronised, the repo rate dated the prior close or reconfirmed today, basket and factors current.
2. **Cost.** The edge exceeds entry cost, exit cost, the funding and balance-sheet charges, and a hurdle. Costs come from the desk's cost table and the live book; charges come from config.
3. **Liquidity.** The stress cash need fits the liquidity budget.
4. **Limits.** Net DV01, expected shortfall, balance sheet and exchange position limits.
5. **Events.** A bond trading very special, settlement fails, a quarter-end or year-end inside the holding period, or few days left before first intention day.

A failed gate returns NO TRADE with the name of the gate.

### Labels

- **LOCKED.** Bought basis, firm term repo to delivery, conversion-factor hedge, and a positive floor after costs and charges. The row shows the repo date, and it is marked CONFIRMED once the trader enters the rate the repo desk reconfirms.
- **EXPECTED.** Mean P&L positive after costs and the 5th percentile inside the loss limit, but no floor. This covers overnight funding, any sold basis, and exits before delivery.
- **NO TRADE.** Everything else.

### Size

The recommended size is the smallest of four caps.

| Cap | Rule |
| --- | --- |
| Cost | Size at which the next clip's execution cost consumes a set share of the edge, from Level 2 depth and cash quote sizes |
| Liquidity | Liquidity budget divided by stress cash need per $100 million |
| Risk | Loss limit divided by expected shortfall per $100 million |
| Exchange | Position limits near expiry, loaded from the CME rulebook |

P&L is recomputed at each size. It is never scaled linearly, because cost, repo capacity and margin all change with size.

### Ranking across contracts

Rows are ranked LOCKED first, then by expected net dollars per dollar of stress cash need. That ratio, return on liquidity, measures the scarce resource in a basis book.

### Hold, close or roll

For an open position the recommender compares three ledgers from today: hold to delivery, unwind now, or roll to the next contract. The roll is judged by the forward financing rate implied by the calendar spread against expected funding for that period.

### Instruments in scope

- **Bought and sold basis.** Both are candidates. A sold basis borrows the bond through reverse repo, and the board shows that CUSIP's reverse-repo rate and specialness.
- **SOFR futures.** Overnight funding can be hedged with One-Month SOFR futures. CME's example hedges a $500 million 10-Year basis for 91 days with 302 contracts: dirty value x 1 bp x days/360, divided by $41.67 per contract ([CME](https://www.cmegroup.com/education/articles-and-reports/hedging-repo-exposure-in-the-treasury-basis.html)). The hedge covers policy-rate moves. It does not cover the desk's own repo spread or a bond's specialness. With a firm term rate on offer, this is the second choice.
- **Options on Treasury futures.** Not used in version 1, because the desk's permission is unconfirmed. The delivery option is harvested by holding or re-hedging. Option prices appear only as volatility inputs.
- **Delivery and basis packages.** Physical delivery is an exit route. An exchange-for-physical package can open or close both legs at one price where the desk has access.

## P&L model

One event ledger computes every P&L number. The forecast, the scenario and the realised result therefore share identical arithmetic.

### The ledger

The ledger processes events in time order: cash purchase and settlement, repo start, roll and interest, coupons, daily futures variation margin, initial-margin changes, the delivery invoice, the tail trade, and fees. P&L is the change in net worth once every obligation has settled.

Variation margin is realised futures P&L, paid or received in cash each day. Initial margin is collateral, not P&L. Both tie up cash, and the ledger charges the funding cost of that cash once.

### Three P&L numbers per candidate

| Number | Question it answers | How it is computed | Horizon |
| --- | --- | --- | --- |
| Locked | What do I get holding to delivery with term repo, if my bond is still CTD? | Deterministic ledger | Delivery |
| Expected | What do I get on average? | Mean of the ledger across simulated paths | 1 week, 1 month, delivery |
| Scenario | What do I get if a named shock happens? | Ledger under the shock, with full repricing | The scenario's own horizon |

### Hold-to-delivery identity

```latex
\begin{aligned}
\Pi ={}& a\left[CF\,F_0 + AI_D - X_0 + C\right] && \text{locked gross carry} \\
&+ (a\,CF - b)\,(F_I - F_0) && \text{hedge mismatch} \\
&+ (a - b)\left(X_D^{\text{tail}} - CF\,F_I - AI_D\right) && \text{tail} \\
&- \text{repo interest} - \text{fees}
\end{aligned}
```

a is face over 100 and b is contracts times contract size over 100. F\_0 is the entry futures price and F\_I the settlement price fixed for the invoice. A conversion-factor hedge makes the second line zero. The third line is the tail: the face not matched one-for-one by contracts, which is sold, bought or closed in futures around delivery. The identity comes from the model specification in the folder and serves as a unit test for the ledger.

### Daily attribution for live positions

| Driver | Meaning |
| --- | --- |
| Carry | Coupon accrual minus actual financing cost |
| Funding surprise | Actual repo against the rate assumed at entry |
| Convergence | Change in futures richness |
| Delivery option | Change in model option value, including CTD switches |
| Hedge residual | Net DV01 and curve exposure times the day's yield moves |
| Execution | Fill prices against the snapshot used for the decision |
| Unexplained | Must stay near zero; a persistent residual is a bug |

The drivers must sum to the ledger's P&L for the day.

### Costs

- **Futures.** The live book at the proposed size.
- **Cash.** Quoted bid and ask at size, plus the desk's cost table for what quotes do not capture.
- **Financing.** Repo interest on actual principal; haircut and margin cash at the internal funding spread; the balance-sheet charge on the gross position.
- **Delivery.** Fees, the tail, and financing between invoice and settlement.

Executable prices already contain the spread, so the ledger does not deduct it again.

## Risk model

A basis position rarely loses money at delivery. It loses when it has to be closed early, so the risk model measures the path as well as the end point.

### Six risks and how each is shown

| Risk | What moves | Shown on the dashboard as | Model |
| --- | --- | --- | --- |
| Basis mark-to-market | Futures richness widens against the position | 5th percentile and expected shortfall over 1 day, 1 week, 1 month | Richness as a mean-reverting residual pulled to zero at delivery; historical simulation |
| Funding | Overnight repo, the term premium, a bond's specialness | Dollar cost per 1 bp of repo; P&L at +25, +50, +100 and +300 bp; turn-date flags | SOFR OIS path plus the desk's spread, plus specialness per CUSIP |
| CTD switch and curve | Yield level and curve slope | Distance to a switch in bp; residual DV01 and key-rate DV01 of the chosen hedge | Pricing-engine grid |
| Cash liquidity | Variation margin on a rally, margin hikes, haircut changes | Peak cash need along each path; its 99th percentile | Ledger run on simulated and stress paths |
| Delivery and squeeze | Specialness, fails, position limits, the tail | Flags with the reason | Rules and thresholds |
| Data and model | Stale or mismatched quotes; inputs outside the calibrated range | LIVE or STALE, VALIDATED or OUTSIDE status on every row | Health checks |

### Statistical view: historical simulation

The simulation redraws history in blocks of consecutive days. Each block carries the joint moves of curve factors, bond-specific spreads, futures richness, the repo spread to SOFR and specialness. Drawing them together keeps the co-movement seen in bad weeks.

1. Scale each historical block to today's volatility.
2. Apply it to today's market and reprice through the pricing engine, so CTD switches are captured.
3. Run the ledger along the path, including margin calls and repo rolls.
4. Report mean, 5th and 1st percentile, expected shortfall, probability of loss, worst drawdown and peak cash need.

All candidates are run on the same paths, so differences between them are not sampling noise. The sample starts in 2025, the history the desk is sure to hold. A sample that short understates tail risk, so sizing also rests on the stress view.

### Stress view: named scenarios

| Scenario | What it tests | Built from |
| --- | --- | --- |
| April 2025 tariff shock | High volatility with orderly funding | Replay of the desk's own data |
| September 2019 repo spike | A short, violent jump in overnight funding | A written shock until the desk's data is confirmed: overnight repo up about 300 bp for one day, then falling back |
| March 2020 dash for cash | Basis cheapening, margin hikes and thin cash markets together | A written shock until the desk's data is confirmed: implied repo 50 bp below term repo, with a margin and haircut increase |
| Quarter-end and year-end turn | Funding premium on the turn dates inside the holding period | The desk's repo history around past turns |
| Level and slope grid | Parallel shifts and steepening or flattening large enough to switch the CTD | Pricing-engine grid |
| Specialness collapse | A bond held special reverts to general collateral | That CUSIP's repo spread set to zero |
| Margin and haircut hike | Higher initial margin and repo haircut with no price move | Config multipliers |

A replay uses the desk's stored data for those dates. A written shock is a set of moves held in config, and the board marks it WRITTEN. SOFR printed 5.25% on 17 September 2019, against 2.20% two business days earlier ([New York Fed](https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2019-09-12&endDate=2019-09-20)). In March 2020 the gap between implied and actual term repo on the June 5-Year contract widened by 50 bp; in April 2025 basis positions were "notably stable" ([Dallas Fed](https://www.dallasfed.org/research/economics/2025/0715)). Stress results carry no probability. Percentiles from the simulation are never called stress.

### Cash liquidity

Futures losses are paid in cash the same day. The matching gain on the bond becomes cash only when the repo is re-margined or the bond is sold. In test case A a 50 bp rally means about $3.0 million of variation margin that day, from a DV01 of $59,978 per bp. The locked profit is $63,379. The economic loss is near zero; the cash need is not.

The liquidity ledger tracks cash day by day: variation margin, initial margin, haircut, repo margin calls and coupons. Its output, peak cash need, drives position size. Exchange initial margin is about 1% to 3% of contract value ([Chicago Fed Letter 517](https://www.chicagofed.org/publications/chicago-fed-letter/2026/517)), and it rises in stress.

### What changes on 31 December 2026

The SEC's central-clearing requirement applies to eligible cash Treasury trades from 31 December 2026 and to eligible repo from 30 June 2027 ([SEC](https://www.sec.gov/securities-topics/treasury-clearing-implementation), page updated 2 December 2026). Clearing changes haircuts and margin on the cash and repo legs. Cross-margining against futures can offset much of it: the Chicago Fed's example shows about 75% less margin. The desk's clearing set-up is not yet known, so the margin model is a config switch: bilateral, cleared, or cleared with cross-margining. The default is cleared with no cross-margin offset, the conservative case.

### Stops

Stop-loss levels are set wider than routine noise. With monthly net-basis volatility near 3 ticks, a stop inside that range closes sound trades and pays the bid-ask twice.

## Reference parameters for a mid-sized bank desk

The desk's funding terms and limits are not yet known. The values below are planning assumptions for a Tier 2 bank's Treasury desk. They are not sourced figures. Each one is a config entry, replaced by the desk's own number before go-live.

### Funding and charges

| Parameter | Reference value | Plausible range | Config key |
| --- | --- | --- | --- |
| Repo haircut on Treasuries | 2% | 0% to 2% | `funding.haircut` |
| Internal funding spread on cash tied up in haircut and margin | 40 bp a year over the repo rate | 20 to 80 bp | `funding.internal_spread_bp` |
| Balance-sheet charge on the gross position | 15 bp a year | 5 to 50 bp | `funding.balance_sheet_bp` |
| Futures initial margin | CME's current schedule; 2% of contract value if missing | 1% to 3% | `margin.initial` |
| Margin model | Cleared, no cross-margin offset | Bilateral, cleared or cross-margined | `margin.model` |
| Age of the repo rate behind a LOCKED label | Prior close, reconfirmed before trading | One day at most | `funding.max_quote_age_days` |

### What the charges do to test case A

| Item | USD | bp a year on cash invested |
| --- | --- | --- |
| Locked P&L before charges | +63,379 | 20.6 |
| Haircut funding: 2% of $99.6 million at 40 bp | -2,457 | 0.8 |
| Initial-margin funding: $1.99 million at 40 bp | -2,455 | 0.8 |
| Balance-sheet charge at 15 bp | -46,070 | 15.0 |
| Locked P&L after charges | +12,397 | 4.0 |

The balance-sheet charge decides the trade. At 5 bp the position keeps $43,110. At 40 bp it loses $64,385. A charge near 40 bp is what full leverage capital would cost, for example 4% capital at a 10% required return. Confirming this one number with treasury matters more than any model refinement.

### Limits and budgets

| Limit | Reference value | Config key |
| --- | --- | --- |
| Gross face, whole basis book | $1.5 billion | `limits.gross_face` |
| Face per contract month | $500 million | `limits.face_per_contract` |
| Face per CUSIP | $300 million, and 2% of the amount outstanding | `limits.face_per_cusip` |
| Futures position | 2% of open interest; CME position limits always apply | `limits.open_interest_share` |
| Net DV01 of the book | $20,000 per bp either way | `limits.net_dv01` |
| Key-rate DV01 per bucket | $10,000 per bp either way | `limits.key_rate_dv01` |
| Expected shortfall, 97.5%, 10 days | $3 million | `limits.expected_shortfall` |
| Worst named stress loss | $7.5 million | `limits.stress_loss` |
| Stress cash budget | $75 million | `limits.cash_budget` |
| Month-to-date loss | Review at $2 million, cut at $4 million | `limits.stop_mtd` |

The values scale together. A book of $1.5 billion in ten-year notes has about $900,000 of DV01 on each leg. A 50 bp rally then calls about $45 million of variation margin, which fits the $75 million budget with room for a margin increase. Monthly net-basis noise of 10 bp of notional, the Dallas Fed figure, is $1.5 million on that book.

## Dashboard layout

The dashboard has six screens. The contract board alone is enough to decide; the other five explain and monitor.

| Screen | Question it answers | Main panels |
| --- | --- | --- |
| 1. Contract board | What do I do now? | One row per contract and expiry: action, label, ticket, locked and expected P&L, risk, cash need |
| 2. Contract detail | Why this trade? | Every deliverable bond with its basis measures; CTD switch map over level and slope; history of locked edge and richness; P&L distribution; ledger preview of the ticket |
| 3. Funding | What will it cost to carry? | Term, overnight and general collateral repo per CUSIP at the prior close; entry of the reconfirmed rate; specials for deliverables; term-versus-overnight break-even; turn-date premium; SOFR futures hedge size |
| 4. Risk and liquidity | What can I lose, and what cash do I need? | Scenario matrix across contracts; stress cash need against budget; limit usage |
| 5. Positions and attribution | How are live trades doing? | P&L by driver, today and since entry; distance to stop; hold, close or roll comparison; delivery calendar |
| 6. Health | Can I trust the numbers? | Feed freshness, model status, last test run, reason for every blocked row |

### Columns of the contract board

| Column | Unit | Meaning |
| --- | --- | --- |
| Contract, expiry, key dates | days | Days to first intention day, last trading day and last delivery day |
| CTD and runner-up | CUSIP | Coupon and maturity; switch distance in bp of yield |
| Gross basis, carry, net basis | 32nds | At executable prices for the proposed size |
| IRR, term repo, locked edge | %, %, bp | Locked edge is IRR minus term repo; the repo date and a confirmed flag sit beside it |
| Break-even repo | % | Term rate at which locked P&L after charges is zero |
| Futures richness | ticks | Market minus model fair price, with its percentile against history at similar days to delivery |
| Action and label | text | Buy basis, sell basis, roll or none; LOCKED, EXPECTED or NO TRADE; a one-line reason |
| Ticket | text | Bond and face, number of contracts, funding, exit |
| Locked P&L | USD | Floor at delivery, after costs and charges |
| Expected P&L | USD | Mean across paths, after costs and charges |
| 5th percentile, 1 month | USD | From the simulation |
| Worst stress | USD | Largest loss among the named scenarios, with the scenario's name |
| Stress cash need | USD | Peak cash under the worst liquidity scenario |
| Return on liquidity | % | Expected P&L divided by stress cash need |
| Maximum size | USD face | Smallest of the four caps, with the binding cap named |
| Status | flags | Data, model and gate status |

### Refresh tiers

- **Daily, before the open.** Repo per CUSIP, baskets, factors, calendars, margins and parameters.
- **Fast, every tick.** Basis arithmetic, locked edge and the ticket.
- **Medium, seconds to a minute.** CTD map, option value, richness and DV01s.
- **Slow, periodic and on demand.** Simulation, stress and sizing, with a full run at end of day. A slow result is marked stale when the CTD or richness moves past a trigger.

A row that fails a gate stays visible with its reason. Hiding it would hide the information that the edge is gone.

## Implementation plan

The dashboard is built and run inside the firm. Claude Opus 5.5 writes the code there, one work package at a time, from this plan. The desk gives data access and signs each gate.

### Eight work packages

The packages run in order. The contract board is usable after package 2, and each later package adds columns to it.

*[Diagram: build roadmap · 8 work packages, 8 gates. See the PDF version.]*

A package starts only after the gate above it is signed. The table gives the scope, the inputs and the gate of each.

| Package | Builds | Needs from the desk | Gate to pass | Effort (estimate) |
| --- | --- | --- | --- | --- |
| 0. Set-up and data | Repository, config files, canonical tables, one adapter per feed, snapshot store, data inventory report | Read access to each feed; sample days; the route for CME reference files | Adapters return valid tables for 20 sample days; the inventory states the first and last date of every feed; the repo file layout is mapped | 1 week |
| 1. Rules | Contract calendar, baskets, conversion factors, accrued interest, invoice | CME deliverable lists and factor tables; security master | The seven CME examples and the factors of cases A to C reproduce exactly; every factor matches CME's table; accrued interest matches the desk's system | 1 week |
| 2. Basis and board | Gross basis, carry, net basis, IRR and forward price for each delivery date; executable prices from the book; CTD ranking; first version of the contract board | Bloomberg access for the comparison | Cases A to C reproduce to six decimals; the two net-basis formulas agree; IRR and net basis match Bloomberg within 0.1 bp and 0.1 of a 32nd on every basket bond for five days | 1 to 2 weeks |
| 3. Funding and ledger | Repo table per CUSIP, specialness, break-even repo, charges, SOFR hedge size; event ledger and cash ledger; LOCKED and NO TRADE labels; funding screen | The repo desk's daily file; the confirm step agreed with the repo desk | Case A as a position reproduces to the dollar, charges included; the hold-to-delivery identity holds; funding cost reconciles with the repo desk's actual rates on sample trades | 1 to 2 weeks |
| 4. Delivery option | Curve fit, two-factor model, fair futures price, richness, CTD switch map, option-adjusted DV01; EXPECTED label | Volatility input; curve history | With zero volatility the fair price equals the lowest forward price divided by conversion factor in the basket; the grid converges; fair value tracks the market on contracts with a stable CTD | 2 to 3 weeks |
| 5. Risk and limits | Historical simulation from 2025, written shocks, stress, cash need on every path, sizing, limits | Limits and charges from risk and treasury | 5th-percentile breaches near 5% in walk-forward tests; the April 2025 replay matches the desk's recorded basis moves; every limit blocks a test trade | 2 to 3 weeks |
| 6. Recommender and positions | Candidates, gates, labels, sizing, ranking; hold, close or roll; positions and attribution screens | Position feed; cost table | The walk-forward backtest reports net P&L after costs and charges by label; no LOCKED trade ends materially below its floor; daily unexplained P&L stays near zero | 2 weeks |
| 7. Shadow run and go-live | Scheduler, monitoring, access control, audit log, run book; paper tickets through one contract cycle, including the roll | A named owner for operations | Shadow P&L reconciles daily; every health alert has an owner; desk sign-off | 1 week of build, then one contract cycle |

The build adds up to 11 to 15 weeks before the shadow run. Estimates assume data access is in place. With Opus 5.5 writing the code, data plumbing and the desk's review of each gate set the pace.

### Who does what

| Role | Does |
| --- | --- |
| Desk lead | Owns the plan, arranges data access, signs every gate, compares the board with Bloomberg |
| Claude Opus 5.5, inside the firm | Writes the tests and the code for one work package at a time, runs them, and reports what passed |
| Repo desk | Supplies the daily repo file per CUSIP and reconfirms a rate before a trade |
| Risk and treasury | Supply limits, haircut, internal funding spread and balance-sheet charge |
| Technology | Hosting, scheduler, access control and market-data entitlements |

### How a package is handed to the model

1. Give the model this plan as Markdown, the config files and the canonical table definitions. It does not need the research reports.
2. Give it one work package, with sample data for that package.
3. It writes the tests first, starting from the test values in this plan, then the code.
4. It runs the whole test suite and writes a gate report: tests passed, numbers reconciled, open issues.
5. The desk lead checks the report against the gate in the table, then signs it or sends it back.
6. The next package starts only then. Earlier tests keep running on every change.

### Rules for the model

These rules go into the project's instruction file, so every session starts with them.

- Engines never read a source system; only adapters do.
- No basket, conversion factor, date, margin or limit is written into code. All come from reference tables and config.
- Every dollar amount goes through the ledger. No screen computes P&L on its own.
- Prices are taken at the executable side, and a cost is deducted once.
- Every stored result carries its snapshot id, config version and code version.
- A failed data or model check blocks the row and shows the reason. The board never shows a guess.
- The dashboard advises. It sends no orders.

### Code layout

One Python package holds the engines. A thin adapter layer feeds them.

| Module | Responsibility |
| --- | --- |
| adapters | One per feed; maps a source to a canonical table |
| rules | Baskets, conversion factors, accrued interest, invoice, calendars |
| market | Snapshots, executable prices from the book, curve |
| basis | Gross and net basis, carry, IRR, CTD ranking |
| funding | Repo table, specialness, charges, break-even repo, SOFR hedge |
| option | Two-factor model, fair futures price, richness, DV01s |
| ledger | Event ledger, cash ledger, attribution |
| risk | Simulation, stress library, limits |
| reco | Candidates, gates, labels, sizing, ranking |
| app | The six screens |
| jobs | Scheduled runs |
| config | Contracts, parameters, limits, scenarios |
| tests | Test values from this plan, then reconciliation tests |

Python with numpy, pandas and scipy is enough. Snapshots go to a columnar store: Parquet files or the firm's time-series database. The screens use a web framework the firm already approves. Nothing needs internet access at run time.

### Daily run

| Job | When | Does |
| --- | --- | --- |
| Reference load | Daily, before the open | Baskets, factors, calendars, margins, security master, the repo file, closing curves, parameters |
| Snapshot | Intraday, every few seconds | Writes synchronised cash quotes and the futures book to the snapshot store |
| Fast calculation | On every snapshot | Basis arithmetic, CTD ranking, locked edge, ticket |
| Model calculation | Every minute | Curve fit, option value, richness, DV01s |
| Risk run | Every 30 minutes and at the close | Simulation, stress, sizing, limits |
| End of day | After the close | Attribution, forecast scoring, archive, health report |

Every run stores its snapshot id, rule and model versions, code commit and random seed. Any number on the board can then be reproduced.

### Controls

- **Read-only.** No package routes orders.
- **Access.** Positions, limits and the cost table are visible to the desk only.
- **Audit.** Each recommendation is stored with its inputs and the label it carried.
- **Change.** A change to a formula or a config value reruns every gate test before release.
- **Model review.** If the firm's policy covers tools that inform trading, the gate reports form the validation file.

### After go-live

- A challenger option model (G2++ with least-squares Monte Carlo), then the wildcard and timing options.
- A regime model for repo and specialness, and intraday repo if the repo desk can supply it.
- A portfolio view: the marginal risk and cash need of a new trade against the existing book.
- The 3-Year and 20-Year contracts, and a fuller sold-basis model with recall and squeeze logic.
- A hedge module using options on Treasury futures, if the desk is permitted to trade them.

## Validation

No number reaches the board until it passes three kinds of test: arithmetic against official figures, forecasts against history, and the full rule set in a walk-forward backtest.

### Arithmetic tests

| Module | Test | Target |
| --- | --- | --- |
| Conversion factors and baskets | CME's seven examples; then CME's published tables across past contract months, new issues and reopenings | Exact to four decimals |
| Accrued interest and invoice | Cases A to C; then exchange examples and actual clearing statements | Exact, contract by contract |
| IRR, carry, net basis | Cases A to C; the net-basis identity; then Bloomberg with aligned inputs | Six decimals on the cases; 0.1 bp and 0.1 of a 32nd against Bloomberg |
| Ledger | Case A as a position; the hold-to-delivery identity; cash and inventory reconcile at every step | To the dollar; no unexplained residual |
| Risk | Signs and units; dollar bump against full reprice; behaviour at a CTD crossover; conversion factor above 1; whole-contract rounding | All pass |

### Backtest design

1. Rebuild each historical day point-in-time: the basket, factors, synchronised prices and the repo quote known that day.
2. Run the recommender exactly as it would have run, then open, hold, roll and close paper trades by its rules.
3. Charge costs from the desk's cost table and fund at the repo rates actually recorded.
4. Report by label, contract and year: net P&L, hit rate, worst drawdown and peak cash need.

Thresholds for the gates and labels are written down before the backtest runs. Parameters are chosen on one window and reported on a later one, because trades overlap for up to three months. The history held starts in 2025, so the backtest covers few contract cycles. Its results check the rules; they do not prove a return.

### Forecast scoring

| Forecast | Scored against | Pass |
| --- | --- | --- |
| Locked P&L | Realised P&L of trades held to delivery | Realised is never materially below the floor |
| Expected P&L | Realised mean by decile of forecast | No systematic bias; higher forecasts earn more |
| 5th percentile | Share of realised outcomes below it | Close to 5% |
| Funding cost | Actual financing paid | Error small against the locked edge |
| CTD probability | The bond that was in fact cheapest at delivery | Well calibrated |

### One layer at a time

The model is scored after each added layer: gross basis only, then exact carry, term repo, execution and margin, rolling funding, the delivery option, and the risk gates. A layer stays only if it improves out-of-sample results. This ladder follows the model specification in the folder.

## Open questions

Seven points remain. None of them blocks work packages 0 to 2.

- [ ] **Balance-sheet charge and funding terms.** What haircut, internal funding spread and balance-sheet charge does treasury apply to the desk? This decides whether most trades clear.
- [ ] **Budgets and limits.** What are the desk's notional, DV01, loss and cash limits from risk?
- [ ] **Repo file layout.** Does each term rate run to the contract's last delivery day or to standard tenors? Does the file give both the repo and the reverse-repo side?
- [ ] **Options on Treasury futures.** Is the desk permitted to trade them? Version 1 does not need them.
- [ ] **Clearing.** How will the desk's cash and repo trades clear after 31 December 2026 and 30 June 2027, and is cross-margining against futures available?
- [ ] **History before 2025.** Does the desk hold intraday cash, Level 2 futures and repo data for September 2019 and March 2020? The inventory in work package 0 answers this.
- [ ] **Delivery operations.** Who handles intention and notice with the clearing firm, and has the desk made or taken delivery before?

## Sources

### How the two reports in the folder were used

The folder holds a model specification (UST\_Basis\_Model\_v2) and a market-structure working paper (US\_Treasury\_Cash\_Futures\_Basis\_Trade). Both were read in full.

| Topic | In the reports | In this plan |
| --- | --- | --- |
| Ledger, sign and unit conventions | Model specification: exact event ledger, variation margin separate from initial margin, no double counting of costs | Adopted as written |
| Delivery-option model | Working paper: G2++ with a 100,000-path least-squares Monte Carlo run daily | Two-factor integration first; G2++ kept as a later challenger |
| Paying for the option's time decay | Working paper: sell futures options against the position | Not used in version 1, since the desk's permission is unconfirmed; hold or re-hedge instead |
| Funding forecast | Working paper: a structural model of reserves, Treasury cash balance and dealer tiers | The repo desk's firm term rate per CUSIP; for overnight funding, the SOFR OIS path plus the desk's measured spread; regime model later |
| Decision rule | Both stop at analytics and field lists | Labels, gates, sizing by cash need, and ranking by return on liquidity |
| Dollar stress figures | Working paper: losses from its own illustrative runs | Not reused; recomputed from the desk's data |
| Market facts for 2026 | Many figures, several not traceable to a source | Only facts confirmed at the pages below are cited |

### Pages opened

- CME Group: [Learn about the Treasuries Delivery Process](https://www.cmegroup.com/education/courses/introduction-to-treasuries/learn-about-the-treasuries-delivery-process.html)
- CME Group: [Understand Treasuries Contract Specifications](https://www.cmegroup.com/education/courses/introduction-to-treasuries/understand-treasuries-contract-specifications)
- CME Group: [The Basics of Treasuries Basis](https://www.cmegroup.com/education/courses/introduction-to-treasuries/the-basics-of-treasuries-basis)
- CME Group: [Get to Know Treasuries CTD](https://www.cmegroup.com/education/courses/introduction-to-treasuries/get-to-know-treasuries-ctd)
- CME Group: [Treasuries Hedging and Risk Management](https://www.cmegroup.com/education/courses/introduction-to-treasuries/treasuries-hedging-and-risk-management)
- CME Group: [Calculating U.S. Treasury Futures Conversion Factors](https://www.cmegroup.com/articles/2024/calculating-us-treasury-futures-conversion-factors.html), 19 January 2024
- CME Group: [Hedging Repo Exposure in the Treasury Basis with One-Month SOFR Futures](https://www.cmegroup.com/education/articles-and-reports/hedging-repo-exposure-in-the-treasury-basis.html), 27 February 2019
- Dallas Fed: [How sensitive is the Treasury cash-futures basis trade to funding condition shifts?](https://www.dallasfed.org/research/economics/2025/0715), 15 July 2025
- Dallas Fed: [Contract design, higher yields make basis trade alternatives attractive](https://www.dallasfed.org/research/economics/2026/1016), 16 October 2026
- Federal Reserve Board: [Decomposing Hedge Funds' U.S. Treasury Exposures](https://www.federalreserve.gov/econres/notes/feds-notes/decomposing-hedge-funds-u-s-treasury-exposures-20260622.html), 22 June 2026
- Chicago Fed: [Chicago Fed Letter No. 517](https://www.chicagofed.org/publications/chicago-fed-letter/2026/517), January 2026
- SEC: [Treasury Clearing Implementation](https://www.sec.gov/securities-topics/treasury-clearing-implementation), updated 2 December 2026
- Federal Reserve Bank of New York: [SOFR, 12 to 20 September 2019](https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2019-09-12&endDate=2019-09-20)

The test values in the calculation section were computed in code for this plan, and the seven CME conversion factors reproduce exactly. The September 2019 SOFR prints come from the [New York Fed's published SOFR data](https://markets.newyorkfed.org/api/rates/secured/sofr/search.json?startDate=2019-09-12&endDate=2019-09-20). The reference parameters for a mid-sized bank are planning assumptions, not sourced figures.
