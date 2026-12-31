# 11 — Trading (BloFin)

Asked by the owner on 2026-12-30: guide me live, and above all be able to trade for real. Code: `legacy/marche.py`
(reads the market), `legacy/bourse.py` (account, orders, journal), `legacy/graphique.html` (chart), `Bourse` and
`FenetreBourse` in `legacy/skycraft.ps1`. Tests: `tests/bourse.py`, `tests/security/LegacyBourse.Tests.ps1`.

## A. What it does

| The user says | SpeakAct |
|---|---|
| « Trading » | Opens the window to link BloFin: play money or real money |
| « Bitcoin » | Opens the chart and explains trend, support, resistance, momentum, usual move |
| « Trade » | Looks at six markets, proposes an order or says there is none |
| « Achète du bitcoin, stop à 47000 » | Prepares the order: size, stop, target, loss and gain in dollars |
| « Ferme ma position » | Prepares the closing |
| « Surveille » | Looks at every new 4-hour candle and proposes; never sends |
| « Bilan » | Results from its own journal |

Markets: BTC, ETH, SOL, XRP, DOGE, LTC (USDT perpetual futures).

## B. Rules that cannot be turned off

1. Every order waits for the Enter key on our window, which shows the exact order. Voice can refuse, never accept.
2. At most 0.5 % of the account at risk per trade, fees included. At most 2 % lost per day; open stops count as lost.
3. Every order leaves with its stop and target. The stop is then looked up at BloFin. Missing: placed separately. Still
   missing: the position is closed and the user is told.
4. The size, stop and loss are recomputed when sending. An order older than 90 seconds is refused.
5. An order whose answer is lost is never sent again: its number is looked up instead.
6. The order fills completely within 0.1 % of the price shown, or not at all.
7. Leverage at most 5, isolated margin, liquidation well beyond the stop.
8. No code withdraws or transfers. The user is told never to tick "Transfer" on the key.
9. A position SpeakAct did not open blocks new trades: its risk is unknown.

## C. What the past says

Real BloFin prices, 6 markets, 2023-01 to 2026-12, fees and funding included. 1 R is the amount at risk.

| Method | 2023–2024 | 2025–2026 |
|---|---|---|
| Bounce on support, 1 h | −0.21 R ± 0.06 (1,870 trades) | −0.20 R ± 0.06 (2,035) |
| Bounce on support, 4 h | −0.15 R ± 0.12 (495) | −0.17 R ± 0.12 (512) |
| Bounce on support, 1 day | −0.22 R ± 0.36 (56) | −0.17 R ± 0.32 (70) |
| Breakout, 1 h | −0.07 R ± 0.10 (1,195) | −0.03 R ± 0.09 (1,395) |
| **Breakout, 4 h (the one used)** | **+0.08 R ± 0.20 (312)** | **+0.12 R ± 0.19 (342)** |
| Breakout, 1 day | +0.59 R ± 0.54 (53) | −0.14 R ± 0.50 (45) |

- **The gain is not proven.** Zero is inside the margin. The method wins 3 times in 10 and lost up to 40 R in a row of
  trades: about 20 % of the account at 0.5 % per trade.
- It was picked among several by looking at both periods, so its real result is probably lower.
- Supports and resistances are shown to explain the market. A bounce is never proposed.
- Trailing-stop variants were tried: same picture on 4 h, losses on 1 day in 2025–2026.

## D. Known limits

- No news or economic calendar yet. Crypto only.
- Not yet tried with a real BloFin key: the answers come from the official documentation and a fake BloFin.
- BloFin: whether your country is accepted must be read by you on BloFin's own terms (their page refuses robots). No VPN to get
  round a country block: the account could be frozen.
- TradingView: manual use only by its terms, so SpeakAct never drives it. Topstep and Tradovate are not built.
