# ============================================================
# AI TradePro - Mutual Fund Analyser
# Data from api.mfapi.in (free, no key required)
# ============================================================
import warnings
warnings.filterwarnings('ignore')

import requests
from datetime import datetime, timedelta

MF_API_BASE = 'https://api.mfapi.in/mf'


def search_mf(query: str) -> list:
    """Search mutual funds by name."""
    try:
        r = requests.get(f'{MF_API_BASE}/search', params={'q': query}, timeout=10)
        data = r.json() if r.ok else []
        return data[:10]
    except Exception as e:
        print(f"[search_mf] Error: {e}")
        return []


def fetch_mf_nav(scheme_code: str) -> dict:
    """Fetch latest NAV for a scheme."""
    try:
        r = requests.get(f'{MF_API_BASE}/{scheme_code}', timeout=10)
        if not r.ok:
            return {'error': 'API error'}
        data = r.json()
        meta = data.get('meta', {})
        nav_list = data.get('data', [])
        latest = nav_list[0] if nav_list else {}
        return {
            'scheme_code': scheme_code,
            'scheme_name': meta.get('scheme_name', 'Unknown'),
            'nav':         float(latest.get('nav', 0)),
            'date':        latest.get('date', ''),
        }
    except Exception as e:
        print(f"[fetch_mf_nav] Error: {e}")
        return {'error': str(e)}


def analyze_mf_performance(scheme_code: str) -> dict:
    """Full NAV history + returns analysis."""
    try:
        r = requests.get(f'{MF_API_BASE}/{scheme_code}', timeout=15)
        if not r.ok:
            return {'error': 'API error'}
        data = r.json()
        meta     = data.get('meta', {})
        nav_list = data.get('data', [])

        if not nav_list:
            return {'error': 'No NAV data found'}

        # Parse and sort ascending
        records = []
        for item in nav_list:
            try:
                dt  = datetime.strptime(item['date'], '%d-%m-%Y')
                nav = float(item['nav'])
                records.append({'date': dt, 'nav': nav})
            except Exception:
                continue
        records.sort(key=lambda x: x['date'])

        if len(records) < 2:
            return {'error': 'Insufficient NAV history'}

        current_nav = records[-1]['nav']
        current_dt  = records[-1]['date']

        def _get_nav_ago(days):
            target = current_dt - timedelta(days=days)
            closest = min(records, key=lambda x: abs((x['date'] - target).days))
            return closest['nav']

        def _ret(days):
            old = _get_nav_ago(days)
            return round((current_nav / old - 1) * 100, 2) if old else 0

        returns = {
            '1W': _ret(7),
            '1M': _ret(30),
            '3M': _ret(90),
            '6M': _ret(180),
            '1Y': _ret(365),
        }

        # Trend: compare 30-day avg vs 90-day avg
        navs_30  = [r['nav'] for r in records[-30:]]
        navs_90  = [r['nav'] for r in records[-90:]] if len(records) >= 90 else navs_30
        avg30    = sum(navs_30) / len(navs_30)
        avg90    = sum(navs_90) / len(navs_90)

        if avg30 > avg90 * 1.01:
            trend = 'Up'
        elif avg30 < avg90 * 0.99:
            trend = 'Down'
        else:
            trend = 'Sideways'

        # Signal
        if returns['1Y'] > 12 and trend == 'Up':
            signal = 'BUY'
            reason = f"Strong 1Y return of {returns['1Y']}% with upward trend."
        elif returns['1Y'] < 0 or returns['6M'] < -5:
            signal = 'REVIEW'
            reason = f"Negative returns ({returns['1Y']}% 1Y). Review before investing."
        else:
            signal = 'HOLD'
            reason = f"Moderate performance ({returns['1Y']}% 1Y). Hold existing investment."

        nav_history = [
            {'date': r['date'].strftime('%Y-%m-%d'), 'nav': r['nav']}
            for r in records[-365:]
        ]

        return {
            'scheme_code': scheme_code,
            'scheme_name': meta.get('scheme_name', 'Unknown'),
            'current_nav': current_nav,
            'nav_date':    current_dt.strftime('%Y-%m-%d'),
            'returns':     returns,
            'trend':       trend,
            'signal':      signal,
            'signal_reason': reason,
            'nav_history': nav_history,
        }

    except Exception as e:
        print(f"[analyze_mf_performance] Error: {e}")
        return {'error': str(e)}


def calculate_sip_returns(monthly_amount: float,
                           years: int,
                           expected_return_pct: float) -> dict:
    """SIP maturity value using standard formula."""
    try:
        r         = (expected_return_pct / 100) / 12  # monthly rate
        n         = years * 12                          # total months
        # FV = P * [((1+r)^n - 1) / r] * (1+r)
        fv        = monthly_amount * (((1 + r) ** n - 1) / r) * (1 + r)
        invested  = monthly_amount * n
        profit    = fv - invested
        ret_pct   = (profit / invested * 100) if invested else 0

        return {
            'monthly_amount':      round(monthly_amount, 2),
            'years':               years,
            'expected_return_pct': expected_return_pct,
            'total_invested':      round(invested, 2),
            'maturity_value':      round(fv, 2),
            'total_returns':       round(profit, 2),
            'returns_pct':         round(ret_pct, 2),
            'wealth_created':      round(profit, 2),
        }
    except Exception as e:
        return {'error': str(e)}
