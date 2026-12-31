from io import BytesIO

import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

BLUE = '#234E70'
GREEN = '#00796B'
RED = '#BA392D'
GOLD = '#A56A00'
FILLS = np.array([28.30, 28.90, 29.50, 30.10])
DAYS = np.array([1, 3, 5, 7])


def panels(figure):
    return figure.subplots(2, 1, sharex=True, height_ratios=[3, 1])


def holdings(axis, times, counts, label='Units', color=GREEN):
    axis.step(times, counts, where='post', color=color, linewidth=2)
    axis.fill_between(times, counts, step='post', color=color, alpha=0.12)
    axis.set(yticks=sorted(set(counts)), ylabel=label, xlabel='Session')


def mark(axis, time, price, label, above=True, color=GREEN):
    axis.scatter(time, price, color=color, marker='^' if above else 'v', s=48, zorder=5)
    axis.annotate(label, (time, price), xytext=(0, 10 if above else -11),
                  textcoords='offset points', ha='center', va='bottom' if above else 'top',
                  color=color, fontsize=9, weight='bold',
                  bbox=dict(facecolor='white', edgecolor='none', alpha=0.88, pad=1))


def true_range(figure):
    axis = figure.subplots()
    axis.vlines([0, 1], [0.6620, 0.6750], [0.6701, 0.6965], color=BLUE, linewidth=4)
    axis.scatter([0, 1], [0.6701, 0.6965], color=BLUE, label='Close')
    axis.axhline(0.6701, color=GOLD, ls='--', label='Previous close')
    for position, low, label, color in [(1.52, 0.6750, 'Daily range\n0.0215', GREEN),
                                        (2.35, 0.6701, 'True Range\n0.0264', RED)]:
        axis.annotate('', (position, low), (position, 0.6965), arrowprops=dict(arrowstyle='<->', color=color))
        axis.text(position + 0.06, (low + 0.6965) / 2, label, color=color, va='center')
    axis.set(xlim=(-0.2, 3.15), xticks=[0, 1], xticklabels=['Nov 15, 2002', 'Nov 18, 2002'],
             ylabel='Heating oil (USD per gallon)')
    axis.legend(loc='upper left')


def unit_size(figure):
    axis = figure.subplots()
    volatility = np.linspace(0.01, 0.035, 1500)
    size = 10000 / (42000 * volatility)
    axis.plot(volatility, size, color=GOLD, label='Before rounding', linewidth=1)
    axis.step(volatility, np.floor(size), color=BLUE, label='Whole contracts', where='post')
    for value, count in [(0.0141, 16), (0.0282, 8)]:
        mark(axis, value, count, f'N = {value}\n{count} contracts')
    axis.set(xlabel='N (USD per gallon)', ylabel='Contracts per Unit', title='Both positions: USD 9,475.20 per 1 N move')
    axis.legend()


def drawdown(figure):
    axis = figure.subplots()
    axis.plot([0, 230], [1000, 770], color=BLUE, label='Account balance')
    axis.step([0, 100, 180, 230], [1000, 800, 640, 640], where='post', color=RED,
              linewidth=2, label='Sizing equity (worked example)')
    axis.axvline(200, color=GOLD, ls=':', label='Alternative second threshold')
    axis.set(xticks=[0, 50, 100, 150, 180, 200, 230], yticks=[640, 800, 820, 900, 1000],
             xlabel='Cumulative loss (thousand USD)', ylabel='Thousand USD')
    axis.legend(loc='lower left', fontsize=8)


def channel(prices, window, operation):
    history = np.lib.stride_tricks.sliding_window_view(prices, window)[:-1]
    return np.r_[np.full(window, np.nan), operation(history, axis=1)]


def breakouts(figure):
    axes = figure.subplots(2, 2, sharex='col', height_ratios=[3, 1])
    for column, direction in enumerate([1, -1]):
        axis, position = axes[:, column]
        close = np.array([100, 101, 102, 101, 99, 98, 99, 100, 101, 100] * 2 +
                         ([102, 101, 102] if direction == 1 else [96, 95, 96]))
        opening = np.r_[100, close[:-1]]
        if direction == -1:
            opening[20] = 96
        high = np.maximum(opening, close) + 0.5
        low = np.minimum(opening, close) - 0.5
        if direction == 1:
            high[20] = 103.5
        times = np.arange(1, 24)
        colors = np.where(close >= opening, GREEN, RED)
        axis.vlines(times, low, high, colors)
        axis.bar(times, np.maximum(abs(close - opening), 0.08), bottom=np.minimum(close, opening), color=colors, width=0.65)
        for levels, operation in [(high, np.max), (low, np.min)]:
            axis.step(times, channel(levels, 20, operation), where='post', color=BLUE)
            axis.hlines(operation(levels[:20]), 1, 21, color=BLUE, linestyle=':')
        trigger = 102.6 if direction == 1 else 97.4
        fill = trigger if direction == 1 else 96
        axis.set(title=f'{"Long" if direction == 1 else "Short"} | trigger {trigger:.1f}',
                 ylim=(93, 105), xlim=(0, 25), ylabel='Price')
        mark(axis, 21, fill, f'Fill {fill:.1f}', direction == 1, GREEN if direction == 1 else RED)
        holdings(position, [1, 21, 23], [0, direction, direction])


def channels(figure, compare=False):
    if compare:
        axis, first, second = figure.subplots(3, 1, sharex=True, height_ratios=[4, 1, 1])
        path = np.r_[np.arange(80, 135), np.arange(135, 166), np.arange(164, 144, -1)]
        days = np.arange(len(path)) - 54
        axis.plot(days, path, color=BLUE, label='Price')
        mark(axis, 1, 135, 'Both enter')
        for window, color, strip, label in [(10, GREEN, first, 'S1'), (20, RED, second, 'S2')]:
            levels = channel(path, window, np.min)
            axis.plot(days, levels, color=color, ls='--', label=f'{window}-day low')
            exit_index = np.flatnonzero(path < levels)[0]
            exit_day = days[exit_index]
            mark(axis, exit_day, path[exit_index], f'{label} exit', False, color)
            holdings(strip, [0, 1, exit_day, days[-1]], [0, 1, 0, 0], label, color)
        first.set_xlabel('')
        mark(axis, 31, 165, 'Peak', color=BLUE)
        axis.set(xlim=(-4, 52), ylim=(109, 174))
    else:
        axis, strip = panels(figure)
        path = np.r_[np.full(35, 120), np.full(20, 99), np.arange(100, 112),
                     np.arange(110, 104, -1), np.arange(106, 126)]
        days = np.arange(len(path)) - 54
        axis.plot(days, path, color=BLUE, label='Price')
        high20 = channel(path, 20, np.max)
        high55 = channel(path, 55, np.max)
        low10 = channel(path, 10, np.min)
        for levels, color, label in [(high20, GREEN, '20-day high'), (high55, GOLD, '55-day high'),
                                     (low10, RED, '10-day low')]:
            axis.step(days, levels, where='post', color=color, ls='--', label=label)
        exit_index = np.flatnonzero((days > 1) & (path < low10))[0]
        skip = np.flatnonzero((days > days[exit_index]) & (path > high20))[0]
        entry = np.flatnonzero((days > days[skip]) & (path > high55))[0]
        mark(axis, 1, 100, 'Buy')
        mark(axis, days[exit_index], path[exit_index], 'Exit', False, RED)
        axis.scatter(days[skip], path[skip], facecolor='white', edgecolor=GREEN, s=75, zorder=5)
        axis.text(days[skip], path[skip] + 2, 'Skip', ha='center', color=GREEN)
        mark(axis, days[entry], path[entry], 'Failsafe', False, GOLD)
        holdings(strip, [0, 1, days[exit_index], days[entry], days[-1]], [0, 1, 0, 1, 1])
        axis.set(xlim=(-3, 40), ylim=(94, 132))
    axis.set_ylabel('Price')
    axis.legend(loc='upper left', ncol=2, fontsize=8)


def pyramid(figure, mode):
    axis, strip = panels(figure)
    fills = FILLS.copy()
    path = [28, 28.3, 28.55, 28.9, 29.1, 29.5, 29.8, 30.1]
    if mode == 'gap':
        fills[-1] = 30.8
        axis.plot(range(7), path[:7], color=BLUE)
        axis.plot([7, 8, 9, 10, 11], [30.8, 31, 29, 28.4, 27.7], color=BLUE)
        axis.hlines(30.1, 5, 7, color=GOLD, ls=':', label='Planned: 30.10')
        axis.hlines(28.4, 7, 10, color=RED, ls='--', label='Fourth stop: 28.40')
        axis.hlines(27.7, 7, 11, color=RED, label='Earlier stops: 27.70')
        mark(axis, 10, 28.4, 'Sell 1', False, RED)
        mark(axis, 11, 27.7, 'Sell 3', False, RED)
        holdings(strip, [0, *DAYS, 10, 11, 12], [0, 1, 2, 3, 4, 3, 0, 0])
        axis.legend(loc='upper left', fontsize=8)
    elif mode == 'stops':
        axis.plot(path + [30.5, 29.3, 27.7], color=BLUE)
        stops = fills - 2.4
        axis.step([*DAYS, 10], [*stops, stops[-1]], where='post', color=RED)
        for day, stop in zip(DAYS, stops):
            axis.text(day + 0.2, stop - 0.35, f'{stop:.2f}', color=RED)
        axis.annotate('', (1, 25.9), (1, 28.3), arrowprops=dict(arrowstyle='<->', color=RED))
        axis.text(1.2, 27, '2 N = 2.40', color=RED)
        mark(axis, 10, 27.7, 'Exit 4', False, RED)
        total = np.zeros(4)
        for index, color in enumerate([BLUE, GREEN, GOLD, RED]):
            loss = np.where(DAYS >= DAYS[index], (fills[index] - stops) / 1.2, 0)
            strip.bar(DAYS, loss, bottom=total, color=color, label=f'Unit {index + 1}')
            total += loss
        strip.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        strip.set(xlabel='Session', ylabel='Risk', yticks=[0, 2, 5])
        strip.legend(loc='center left', bbox_to_anchor=(1, 0.5), fontsize=8)
    else:
        axis.plot(path + [30.6, 30.85, 31.1], color=BLUE)
        for day, price in zip(DAYS[1:], fills[1:]):
            axis.annotate('', (day + 0.35, price), (day + 0.35, price - 0.6),
                          arrowprops=dict(arrowstyle='<->', color=GOLD))
            axis.text(day + 0.45, price - 0.3, '0.60', color=GOLD, va='center')
        holdings(strip, [0, *DAYS, 10], [0, 1, 2, 3, 4, 4])
    for day, price in zip(DAYS, fills):
        mark(axis, day, price, f'{price:.2f}')
    axis.margins(x=0.1, y=0.2)
    axis.set_ylabel('Crude oil (USD per barrel)')


def whipsaw(figure):
    axes = figure.subplots(2, 2, sharex=True, sharey='row', height_ratios=[3, 1])
    for column, stop in enumerate([25.9, 27.7]):
        axis, strip = axes[:, column]
        axis.plot([28, 28.3, 28, 27.7, 27.5, 27.9, 28.3, 28.5], color=BLUE)
        axis.axhline(stop, color=RED, ls='--')
        axis.set(title='Standard' if column == 0 else 'Whipsaw', ylim=(25.4, 29.2), xlim=(-0.5, 7.8))
        mark(axis, 1, 28.3, 'Buy')
        if column:
            mark(axis, 3, stop, 'Exit 27.70', False, RED)
            mark(axis, 6, 28.3, 'Re-enter')
        else:
            axis.text(0, 26, 'Stop 25.90', color=RED)
        holdings(strip, [0, 1, 3, 6, 7], [0, 1, 1 - column, 1, 1])
    axes[0, 0].set_ylabel('Crude oil (USD per barrel)')


def ranking(figure):
    axis = figure.subplots()
    weeks = np.arange(14)
    for end, color, label in [(4, GREEN, 'Selected'), (2, GOLD, 'Skipped')]:
        values = end * np.array([0, .1, .05, .22, .28, .4, .35, .52, .68, .6, .72, .69, .8, 1])
        axis.plot(weeks, values, color=color)
        mark(axis, 13, end, f'{label}: +{end} N', end == 4, color)
    axis.set(xlabel='Weeks', ylabel='Price change in N', xlim=(0, 15), ylim=(-0.3, 5),
             title='Closely correlated markets: 5 of 6 long Units already held')


CHARTS = {
    'fig-true-range': true_range,
    'fig-unit-size': unit_size,
    'fig-drawdown-sizing': drawdown,
    'fig-breakout-entries': breakouts,
    'fig-system1-failsafe': channels,
    'fig-adding-units': lambda figure: pyramid(figure, 'adds'),
    'fig-standard-stops': lambda figure: pyramid(figure, 'stops'),
    'fig-gap-stops': lambda figure: pyramid(figure, 'gap'),
    'fig-whipsaw': whipsaw,
    'fig-channel-exits': lambda figure: channels(figure, compare=True),
    'fig-signal-ranking': ranking,
}


def render(key):
    figure = Figure(figsize=(8, 4.6), layout='constrained')
    CHARTS[key](figure)
    if key != 'fig-true-range':
        figure.suptitle('Illustrative example', fontsize=9, color=BLUE)
    for axis in figure.axes:
        axis.spines[['top', 'right']].set_visible(False)
        axis.set_axisbelow(True)
        axis.grid(axis='y', color='#DBE4E7')
        axis.tick_params(labelsize=9)
    buffer = BytesIO()
    figure.savefig(buffer, format='png', dpi=200)
    buffer.seek(0)
    return buffer