from pandas import DataFrame
import talib.abstract as ta
import freqtrade.vendor.qtpylib.indicators as qtpylib
from freqtrade.strategy import IStrategy, IntParameter, CategoricalParameter
from technical.indicators import ichimoku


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
        dataframe["ema_fast"] = ta.EMA(dataframe, timeperiod=self.ema_period.value)

        ichi = ichimoku(
            dataframe,
            conversion_line_periods=9,
            base_line_periods=self.kijun_period.value,
            laggin_span=52,
            displacement=26,
        )
        dataframe["kijun"] = ichi["kijun_sen"]

        dataframe["volume_usdt"] = dataframe["volume"] * dataframe["close"]
        dataframe["volume_usdt_mean_20"] = dataframe["volume_usdt"].rolling(20).mean()

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                qtpylib.crossed_above(dataframe["ema_fast"], dataframe["kijun"])
                & (dataframe["volume_usdt_mean_20"] > self.min_volume_usdt.value)
                & (dataframe["volume"] > 0)
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            qtpylib.crossed_below(dataframe["ema_fast"], dataframe["kijun"]),
            "exit_long",
        ] = 1
        return dataframe
