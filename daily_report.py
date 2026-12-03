# ============================================================
# AI TradePro - Daily Paper Trading & HTML Report Generator
# ============================================================
import os
import json
from datetime import datetime
from modules.paper_trading import get_paper_portfolio_status, auto_scan_and_execute
from modules.market_regime import get_market_regime


def run_daily_report() -> dict:
    # 1. Mark-to-market live prices and evaluate SL/T1/T2 triggers
    status = get_paper_portfolio_status()

    # 2. If weekday (Mon-Fri) and sufficient cash + slots, deploy top setup
    is_weekday = datetime.now().weekday() < 5
    new_trades = []
    if is_weekday and status.get('cash', 0) >= 5000 and len(status.get('open_positions', [])) < 4:
        res = auto_scan_and_execute(max_new_trades=1)
        new_trades = res.get('trades_executed', [])
        status = res.get('status', status)

    regime = get_market_regime()

    # 3. Render HTML report
    pnl = status.get('total_pnl', 0.0)
    pnl_pct = status.get('total_pnl_pct', 0.0)
    pnl_color = '#089981' if pnl >= 0 else '#f23645'
    pnl_sign = '+' if pnl >= 0 else ''

    open_rows = ''
    for p in status.get('open_positions', []):
        up = p.get('unrealized_pnl', 0.0)
        up_pct = p.get('unrealized_pnl_pct', 0.0)
        c = '#089981' if up >= 0 else '#f23645'
        s = '+' if up >= 0 else ''
        open_rows += (
            f"<tr>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'><b>{p['symbol']}</b></td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>{p['shares']}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>&#8377;{p['entry_price']:,.2f}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>&#8377;{p['current_price']:,.2f}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;color:#f23645;'>&#8377;{p['stop_loss']:,.2f}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;color:#089981;'>&#8377;{p['target_1']:,.2f} / &#8377;{p['target_2']:,.2f}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;color:{c};'>{s}&#8377;{up:,.2f} ({s}{up_pct}%)</td>"
            f"</tr>"
        )
    if not open_rows:
        open_rows = "<tr><td colspan='7' style='padding:12px;text-align:center;color:#787b86;border:1px solid #e0e3eb;'>No open positions.</td></tr>"

    closed_rows = ''
    for t in status.get('closed_trades', [])[-10:][::-1]:
        rp = t.get('realized_pnl', 0.0)
        rp_pct = t.get('realized_pnl_pct', 0.0)
        c = '#089981' if rp >= 0 else '#f23645'
        s = '+' if rp >= 0 else ''
        closed_rows += (
            f"<tr>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'><b>{t['symbol']}</b></td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>{t['shares']}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>&#8377;{t['entry_price']:,.2f}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>&#8377;{t['exit_price']:,.2f}</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;color:{c};'>{s}&#8377;{rp:,.2f} ({s}{rp_pct}%)</td>"
            f"<td style='padding:8px 10px;border:1px solid #e0e3eb;'>{t.get('exit_reason', '')}</td>"
            f"</tr>"
        )

    closed_section = ''
    if closed_rows:
        closed_section = f"""
        <h3 style="margin:16px 0 10px;font-size:14px;color:#131722;">Recent Closed Trades</h3>
        <table style="width:100%;border-collapse:collapse;font-size:12px;margin-bottom:18px;">
          <thead>
            <tr style="background:#1e222d;color:#ffffff;text-align:left;">
              <th style="padding:8px 10px;border:1px solid #2a2e39;">Symbol</th>
              <th style="padding:8px 10px;border:1px solid #2a2e39;">Qty</th>
              <th style="padding:8px 10px;border:1px solid #2a2e39;">Entry</th>
              <th style="padding:8px 10px;border:1px solid #2a2e39;">Exit</th>
              <th style="padding:8px 10px;border:1px solid #2a2e39;">Realized P&amp;L</th>
              <th style="padding:8px 10px;border:1px solid #2a2e39;">Reason</th>
            </tr>
          </thead>
          <tbody>{closed_rows}</tbody>
        </table>
        """

    today_str = datetime.now().strftime('%Y-%m-%d %H:%M')
    html = f"""<div style="font-family:Arial,Helvetica,sans-serif;background:#f4f6f9;padding:20px;color:#1e222d;">
  <div style="max-width:680px;margin:0 auto;background:#ffffff;border-radius:10px;border:1px solid #e0e3eb;overflow:hidden;">
    <div style="background:#131722;color:#f0f3fa;padding:18px 22px;border-bottom:3px solid #2962ff;">
      <h2 style="margin:0;font-size:18px;">AI TradePro — Daily Paper Trading Report</h2>
      <p style="margin:4px 0 0;font-size:12px;color:#9ba1b0;">&#8377;50,000 Live Market Challenge • NSE/BSE • {today_str}</p>
    </div>
    <div style="padding:18px 22px;">
      <h3 style="margin:0 0 10px;font-size:14px;color:#131722;">1. Market Regime</h3>
      <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:18px;">
        <tr>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Regime</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;color:{regime.get('color','#089981')};font-weight:bold;">{regime.get('regime')}</td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Nifty 50</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">{regime.get('nifty_price'):,.2f} ({regime.get('nifty_change_1d')}%)</td>
        </tr>
        <tr>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>India VIX</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">{regime.get('vix_value')} ({regime.get('vix_status')})</td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>New Trades Today</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">{len(new_trades)}</td>
        </tr>
      </table>

      <h3 style="margin:0 0 10px;font-size:14px;color:#131722;">2. Portfolio Summary</h3>
      <table style="width:100%;border-collapse:collapse;font-size:13px;margin-bottom:18px;">
        <tr>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Initial Capital</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">&#8377;{status.get('initial_capital',50000):,.2f}</td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Current Equity</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;font-weight:bold;">&#8377;{status.get('current_portfolio_value',50000):,.2f}</td>
        </tr>
        <tr>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Total P&amp;L</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;color:{pnl_color};font-weight:bold;">{pnl_sign}&#8377;{pnl:,.2f} ({pnl_sign}{pnl_pct}%)</td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Available Cash</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">&#8377;{status.get('cash',0):,.2f}</td>
        </tr>
        <tr>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Win Rate</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">{status.get('win_rate',0)}%</td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;background:#f8f9fd;"><b>Friction Paid</b></td>
          <td style="padding:8px 10px;border:1px solid #e0e3eb;">&#8377;{status.get('total_friction_paid',0):,.2f}</td>
        </tr>
      </table>

      <h3 style="margin:0 0 10px;font-size:14px;color:#131722;">3. Active Open Positions ({len(status.get('open_positions', []))})</h3>
      <table style="width:100%;border-collapse:collapse;font-size:12px;margin-bottom:18px;">
        <thead>
          <tr style="background:#1e222d;color:#ffffff;text-align:left;">
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Symbol</th>
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Qty</th>
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Entry</th>
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Live</th>
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Stop Loss</th>
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Target 1 / 2</th>
            <th style="padding:8px 10px;border:1px solid #2a2e39;">Unrealized P&amp;L</th>
          </tr>
        </thead>
        <tbody>{open_rows}</tbody>
      </table>
      {closed_section}
    </div>
  </div>
</div>"""

    out_path = os.path.join(os.path.dirname(__file__), 'data', 'latest_report.html')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)

    summary = {
        'report_path': out_path,
        'equity': status.get('current_portfolio_value'),
        'total_pnl': pnl,
        'total_pnl_pct': pnl_pct,
        'cash': status.get('cash'),
        'open_positions': len(status.get('open_positions', [])),
        'new_trades_executed': [t['symbol'] for t in new_trades],
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == '__main__':
    run_daily_report()
