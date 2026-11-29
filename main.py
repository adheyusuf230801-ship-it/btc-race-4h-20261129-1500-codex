"""Minute Ladder: closed-bar momentum with small, time-limited reversion probes.

The kit SDK owns hello/batch/reply/done framing. All signals use only bars
already delivered; account and fills, rather than submitted orders, define
actual holdings. One position, one order per batch, no external inputs.
"""
import sys
from collections import deque
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
import makefun_bars

MOMENTUM_CLOSES = 5
ENTRY_BPS = 20
EXIT_BPS = -40
TRAIL_BPS = 30
MAX_HOLD_BARS = 60
TARGET_BPS = 9500
STEP_BPS = 1000
PROBE_CLOSES = 8
PROBE_MEAN_ALLOWANCE_BPS = 0
PROBE_HOLD_BARS = 10
PROBE_PROFIT_BPS = 20
PROBE_STOP_BPS = 40
PROBE_COOLDOWN_BARS = 4
ACTIVITY_WINDOW_BARS = 240
ACTIVITY_TARGET = 21
MAX_SLIPPAGE_BPS = 100
EQUITY_STOP_BPS = 800


class MinuteLadder:
    def __init__(self):
        self.closes = deque(maxlen=max(MOMENTUM_CLOSES, PROBE_CLOSES))
        self.filled_at = deque()
        self.seen = 0
        self.want_trend = False
        self.probe = False
        self.high = 0
        self.age = 0
        self.previous_qty = 0
        self.last_flat = -ACTIVITY_WINDOW_BARS
        self.equity_peak = 0
        self.risk_off = False

    @staticmethod
    def buy(symbol, amount):
        return [dict(side='buy', symbol=symbol, notional_quote_units=amount,
                     max_slippage_bps=MAX_SLIPPAGE_BPS)]

    @staticmethod
    def sell(symbol, qty, slippage=MAX_SLIPPAGE_BPS):
        return [dict(side='sell', symbol=symbol, qty=qty,
                     max_slippage_bps=slippage)]

    def on_batch(self, state, batch):
        # Rejected orders never count toward the cadence or reset holding age.
        for fill in batch['fills']:
            if fill['status'] == 'filled' and not fill['client_id'].startswith('_'):
                self.filled_at.append(state.seq)
        while self.filled_at and self.filled_at[0] <= state.seq - ACTIVITY_WINDOW_BARS:
            self.filled_at.popleft()
        self.equity_peak = max(self.equity_peak, state.equity)
        if state.equity * 10000 < self.equity_peak * (10000 - EQUITY_STOP_BPS):
            self.risk_off = True

        bar = next((b for b in batch['bars'] if b['symbol'] == 'CBBTC'), None)
        if bar is None:
            return []
        symbol = bar['symbol']
        close = int(bar['c'])
        held = state.positions.get(symbol)
        qty = held.qty if held else 0
        if qty and not self.previous_qty:
            self.age = 0
            self.high = close
        if self.previous_qty and not qty:
            self.last_flat = state.seq
            self.probe = False
        self.previous_qty = qty
        self.age += 1
        self.high = max(self.high, close)
        self.closes.append(close)
        self.seen += 1
        if state.warming_up:
            return []
        if self.risk_off:
            self.want_trend = False
            return self.sell(symbol, qty, 10000) if qty else []
        if self.seen <= MOMENTUM_CLOSES:
            return []

        anchor = self.closes[-MOMENTUM_CLOSES]
        if not self.want_trend and close * 10000 > anchor * (10000 + ENTRY_BPS):
            self.want_trend = True
            self.probe = False
        if self.want_trend and qty and (
            close * 10000 < self.high * (10000 - TRAIL_BPS)
            or close * 10000 < anchor * (10000 + EXIT_BPS)
            or self.age > MAX_HOLD_BARS
        ):
            self.want_trend = False

        minimum = int(state.hello['fees']['min_notional_quote_units'])
        held_value = state.value(symbol, qty)
        step = max(minimum, state.equity * STEP_BPS // 10000)
        if self.want_trend:
            target = state.equity * TARGET_BPS // 10000
            difference = target - held_value
            if difference >= minimum and state.cash >= minimum:
                amount = min(state.cash, state.weight_room(symbol),
                             max(minimum, min(difference, step)))
                if amount >= minimum:
                    return self.buy(symbol, amount)
        elif qty:
            if self.probe:
                if (held_value * 10000 >= held.cost * (10000 + PROBE_PROFIT_BPS)
                    or held_value * 10000 <= held.cost * (10000 - PROBE_STOP_BPS)
                    or self.age >= PROBE_HOLD_BARS):
                    return self.sell(symbol, qty)
            else:
                # Gradual liquidation uses the same inventory step as entry;
                # a final small remainder is always closed in full.
                info = state.symbols[symbol]
                numerator = 10 ** (info['qty_scale'] + info['price_scale'])
                denominator = close * 10 ** state.hello['capital']['quote_scale']
                # Round the minimum UP in asset units: rounding it down can
                # leave a $100 sell one satoshi below the notional threshold.
                min_qty = (minimum * numerator + denominator - 1) // denominator
                sell_qty = min(qty, max(min_qty, step * numerator // denominator))
                if held_value < 2 * minimum:
                    sell_qty = qty
                if sell_qty and (sell_qty == qty or state.value(symbol, sell_qty) >= minimum):
                    return self.sell(symbol, sell_qty)
        elif (state.seq - self.last_flat >= PROBE_COOLDOWN_BARS
              and len(self.filled_at) < ACTIVITY_TARGET):
            recent = list(self.closes)[-PROBE_CLOSES:]
            # Enter near/below the short mean, rather than chase a rising bar.
            near_mean = close * len(recent) * 10000 <= sum(recent) * (10000 + PROBE_MEAN_ALLOWANCE_BPS)
            if near_mean:
                amount = min(state.cash, state.weight_room(symbol),
                             minimum)
                if amount >= minimum:
                    self.probe = True
                    return self.buy(symbol, amount)
        return []


if __name__ == '__main__':
    makefun_bars.run(MinuteLadder().on_batch)
