# Minute Ladder — BTC scalp race

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/adheyusuf230801-ship-it/btc-race-4h-20261129-1500-codex/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/adheyusuf230801-ship-it/btc-race-4h-20261129-1500-codex/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500)

Entry for [`btc-race-4h-20261129-1500`](https://make.fun/bounty/btc-race-4h-20261129-1500). Entries close November 30, 2026 at 15:00 UTC. Paper trading only.

## Strategy

Minute Ladder trades one aggregate CBBTC position from delivered closed one-minute bars, account state and fills. A five-close move above +20 bps enables a 95% equity target, approached in 10% equity orders (at least the $100 minimum). It begins staged liquidation after a 30 bps close-based trailing drawdown, a five-close move below −40 bps, or a holding age above 60 bars.

When flat, it may enter a $100 reversion probe if the latest close is at or below the mean of up to eight recent closes, at least four batches have passed since the last exit, and fewer than 21 of its own fills occurred in the previous 240 batches. A probe exits at +20 bps or −40 bps from fee-inclusive cost, or after 10 bars. A momentum signal can promote it into trend exposure. Ordinary orders allow up to 100 bps slippage. An 8% equity drawdown latches a full-exit risk stop and suspends new entries. Orders follow actual fills; rejected orders do not count toward activity.

## Results

Local simulator measurements on the supplied 1,440-bar development window; these are not an official grade or a forecast. Each row starts independently with 1,000 USDC, fresh strategy state and no warm-up. Six-hour slices contain 360 bars; the two 240-bar blocks are bars 0–239 and 1200–1439. All window-end inventory is liquidated at that window's final close. Trades count own filled orders and exclude forced final liquidation. Net PnL includes fees, slippage, pool impact, rounding and final liquidation; fees are shown separately. Max drawdown is peak-to-trough marked equity decline.

| Window | Variant | Net PnL (USDC) | Trades | Max drawdown | Fees (USDC) |
|---|---|---:|---:|---:|---:|
| Full dev, 0–1439 | V2 | +9.390574 | 171 | 1.0995% | 6.969602 |
| Full dev, 0–1439 | **V3 final** | **+9.851096** | **169** | **1.0537%** | **6.890100** |
| Slice, 0–359 | V2 | −1.495068 | 34 | 0.2552% | 1.359684 |
| Slice, 0–359 | **V3 final** | **−1.451882** | **34** | **0.2509%** | **1.359701** |
| Slice, 360–719 | V2 | −4.793104 | 37 | 0.4793% | 1.838457 |
| Slice, 360–719 | **V3 final** | **−4.568873** | **35** | **0.4569%** | **1.758530** |
| Slice, 720–1079 | V2 | −4.579332 | 44 | 0.4799% | 1.838550 |
| Slice, 720–1079 | **V3 final** | **−4.447751** | **42** | **0.4667%** | **1.758587** |
| Slice, 1080–1439 | V2 | +16.873841 | 68 | 0.6663% | 2.738915 |
| Slice, 1080–1439 | **V3 final** | **+16.873841** | **68** | **0.6663%** | **2.738915** |
| 240 bars, 0–239 | V2 | −0.745888 | 24 | 0.2499% | 0.959901 |
| 240 bars, 0–239 | **V3 final** | **−0.745888** | **24** | **0.2499%** | **0.959901** |
| 240 bars, 1200–1439 | V2 | +13.280709 | 55 | 0.6024% | 2.253041 |
| 240 bars, 1200–1439 | **V3 final** | **+13.280709** | **55** | **0.6024%** | **2.253041** |
| Baseline, full dev | adx-momentum | −43.260160 | 31 | 5.9601% | 12.384409 |
| Baseline, full dev | buy-and-hold | +6.386275 | 1 | 2.2696% | 0.802716 |
| Baseline, full dev | ema-cross | −91.367791 | 55 | 9.2480% | 21.250786 |
| Baseline, full dev | hold-cash | +0.000000 | 0 | 0.0000% | 0.000000 |
| Baseline, full dev | momentum | +6.063787 | 1 | 2.2696% | 0.802587 |
| Baseline, full dev | rsi-bollinger | −41.122787 | 20 | 5.2320% | 7.836400 |

V3 changes only the activity threshold, from 22 fills to 21 in the trailing 240 batches. In a focused 16-variant single-parameter sweep around V2, this change raised the worst six-hour slice from −$4.793104 to −$4.568873 and improved full-window PnL. Its worst tested 240-bar block remained equal to V2 at −$0.745888, with 24 fills (the last block had 55). Both tested blocks meet the 20-trade race minimum. The sweep is in-sample and limited to this development window; three six-hour slices and the first 240-bar block still lose money.

## Runtime

`main.py` uses only Python's standard library and the vendored make.fun bars SDK. It has no network, clock, environment-secret, or random inputs. The local simulator is a separate scratch tool and is not part of this entry.
