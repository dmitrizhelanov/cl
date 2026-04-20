from pandas import DataFrame
import talib.abstract as ta
import freqtrade.vendor.qtpylib.indicators as qtpylib
from freqtrade.strategy import IStrategy, IntParameter, CategoricalParameter


class Step6_EMA_Kijun_4h(IStrategy):
    INTERFACE_VERSION = 3

    timeframe = "4h"
    can_short = False

    startup_candle_count = 100
    process_only_new_candles = True

    use_exit_signal = True
    exit_profit_only = False

    max_open_trades = 5

    stoploss = -0.05
    minimal_roi = {"0": 100}
    trailing_stop = False

    ema_period = IntParameter(5, 30, default=9, space="buy", optimize=True)
    kijun_period = IntParameter(20, 60, default=26, space="buy", optimize=True)
    min_volume_usdt = CategoricalParameter(
        [500_000_000, 1_000_000_000, 2_000_000_000, 5_000_000_000],
        default=1_000_000_000,
        space="buy",
        optimize=True,
    )

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        for p in range(5, 31):
            dataframe[f"ema_{p}"] = ta.EMA(dataframe, timeperiod=p)

        for p in range(20, 61):
            dataframe[f"kijun_{p}"] = (
                dataframe["high"].rolling(p).max()
                + dataframe["low"].rolling(p).min()
            ) / 2

        dataframe["volume_usdt"] = dataframe["volume"] * dataframe["close"]
        dataframe["volume_usdt_sma20"] = dataframe["volume_usdt"].rolling(20).mean()

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        ema = dataframe[f"ema_{self.ema_period.value}"]
        kijun = dataframe[f"kijun_{self.kijun_period.value}"]

        dataframe.loc[
            (
                qtpylib.crossed_above(ema, kijun)
                & (dataframe["volume_usdt_sma20"] > self.min_volume_usdt.value)
                & (dataframe["volume"] > 0)
            ),
            ["enter_long", "enter_tag"],
        ] = (1, "ema_x_kijun_up")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        ema = dataframe[f"ema_{self.ema_period.value}"]
        kijun = dataframe[f"kijun_{self.kijun_period.value}"]

        dataframe.loc[
            qtpylib.crossed_below(ema, kijun),
            ["exit_long", "exit_tag"],
        ] = (1, "ema_x_kijun_down")
        return dataframe
