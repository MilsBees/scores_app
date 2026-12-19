"""The "Games Over Time" charts on the Yamb, Squash and Sjoelen statistics pages (shared-021).

Each page hands over the dates its games were played on; this builds the bars. The periods are
those of the time period selector planned after this (modelled on Lichess's rating charts). Until
that selector exists, the pages show DEFAULT_PERIOD.
"""
import calendar
from collections import Counter
from datetime import date, timedelta

PERIODS = {
    '3m': 'Past 3 months',
    '6m': 'Past 6 months',
    '1y': 'Past year',
    'ytd': 'Year to date',
    'all': 'All',
}
DEFAULT_PERIOD = '1y'

# Fixed English names: the server's language settings can't change the labels.
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
          'October', 'November', 'December']
WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']


def period_start(period, today, first_game):
    """The first day of `period` up to and including `today`. `first_game` is used for 'all'."""
    if period == 'ytd':
        return date(today.year, 1, 1)
    if period == 'all':
        return min(first_game, today) if first_game else today
    months = {'3m': 3, '6m': 6, '1y': 12}[period]
    return _months_back(today, months) + timedelta(days=1)


def games_over_time(game_dates, today, period=DEFAULT_PERIOD):
    """Chart data: one bar per day, week or month, with the number of games played in it.

    game_dates: the day of each game (one entry per game). Days after `today` are left out.
    """
    if period not in PERIODS:
        period = DEFAULT_PERIOD
    game_dates = list(game_dates)
    start = period_start(period, today, min(game_dates, default=None))
    bucket = _bucket_size(period, start, today)
    counts = Counter(_bucket_of(day, bucket) for day in game_dates if start <= day <= today)
    buckets = []
    first = _bucket_of(start, bucket)
    for begin in _bucket_starts(first, today, bucket):
        label, title = _labels(begin, bucket)
        buckets.append({'label': label, 'title': title, 'count': counts.get(begin, 0)})
    return {
        'period': period,
        'period_label': PERIODS[period],
        'bucket': bucket,
        'start': start.isoformat(),
        'end': today.isoformat(),
        'total': sum(counts.values()),
        'buckets': buckets,
    }


def _months_back(day, months):
    years, month0 = divmod(day.month - 1 - months, 12)
    year, month = day.year + years, month0 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _bucket_size(period, start, today):
    if period == '3m':
        return 'day'
    if period == 'all' and (today - start).days > 366:
        return 'month'
    return 'week'


def _bucket_of(day, bucket):
    if bucket == 'week':
        return day - timedelta(days=day.weekday())  # weeks start on Monday
    if bucket == 'month':
        return day.replace(day=1)
    return day


def _bucket_starts(first, last, bucket):
    begin = first
    while begin <= last:
        yield begin
        if bucket == 'month':
            begin = date(begin.year + begin.month // 12, begin.month % 12 + 1, 1)
        else:
            begin += timedelta(days=7 if bucket == 'week' else 1)


def _labels(begin, bucket):
    """(short label under the bar, full title when hovering)."""
    month = MONTHS[begin.month - 1]
    if bucket == 'month':
        return f'{month[:3]} {begin.year}', f'{month} {begin.year}'
    short = f'{begin.day} {month[:3]}'
    if bucket == 'week':
        return short, f'Week of {short} {begin.year}'
    return short, f'{WEEKDAYS[begin.weekday()]} {short} {begin.year}'
