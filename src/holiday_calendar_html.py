from __future__ import annotations

from datetime import date
from pathlib import Path
import calendar
import html
import holidays


__all__ = [
    "DEFAULT_OUTPUT_PATH",
    "CUSTOM_EVENTS",
    "build_html_document",
    "export_holiday_calendar_html",
]

DEFAULT_OUTPUT_PATH = Path("../Win_Downloads/market_performance.html")

# カスタム予定・有給休暇などを簡単に書き足せる辞書 (YYYY-MM-DD -> ラベル)
CUSTOM_EVENTS: dict[str, str] = {
    "2026-12-28": "Annual Leave",
    "2026-12-29": "Annual Leave",
}


def _iter_months(start_year: int, start_month: int, months_count: int) -> list[tuple[int, int]]:
    if months_count < 1:
        raise ValueError("months_count must be at least 1.")
    result: list[tuple[int, int]] = []
    idx = start_year * 12 + (start_month - 1)
    for offset in range(months_count):
        cur = idx + offset
        result.append((cur // 12, (cur % 12) + 1))
    return result


def _get_holiday_maps(years: set[int]) -> tuple[dict[date, str], dict[date, str]]:
    sorted_years = sorted(years)
    jp_cal = holidays.country_holidays("JP", years=sorted_years)
    sg_cal = holidays.country_holidays("SG", years=sorted_years)
    return dict(jp_cal), dict(sg_cal)


def _normalize_custom_events(custom_events: dict[str, str] | None) -> dict[date, str]:
    merged: dict[str, str] = dict(CUSTOM_EVENTS)
    if custom_events:
        merged.update(custom_events)

    normalized: dict[date, str] = {}
    for k, v in merged.items():
        if v and str(v).strip():
            normalized[date.fromisoformat(str(k).strip())] = str(v).strip()
    return normalized


def _build_month_card(
    year: int,
    month: int,
    today: date,
    jp_holidays: dict[date, str],
    sg_holidays: dict[date, str],
    custom_map: dict[date, str],
) -> str:
    cal = calendar.Calendar(firstweekday=calendar.SUNDAY)
    weeks = cal.monthdayscalendar(year, month)
    month_title = f"{year}年{month}月 ({calendar.month_abbr[month]} {year})"

    headers = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    th_html = "".join(f"<th>{h}</th>" for h in headers)

    body_rows: list[str] = []
    month_notes: list[str] = []

    for week in weeks:
        tds: list[str] = []
        for day in week:
            if day == 0:
                tds.append('<td class="empty"></td>')
                continue

            d_obj = date(year, month, day)
            jp_name = jp_holidays.get(d_obj)
            sg_name = sg_holidays.get(d_obj)
            custom_name = custom_map.get(d_obj)
            is_today = d_obj == today

            classes = ["day-cell"]
            if is_today:
                classes.append("today")

            # セル背景の優先度: Custom(Annual Leave等) > 両国祝日 > JP > SG
            if custom_name:
                classes.append("custom-day")
            elif jp_name and sg_name:
                classes.append("hol-both")
            elif jp_name:
                classes.append("hol-jp")
            elif sg_name:
                classes.append("hol-sg")

            badges: list[str] = []
            if is_today:
                badges.append('<span class="badge badge-today">TODAY</span>')
            if jp_name:
                badges.append(
                    f'<span class="badge badge-jp" title="{html.escape(jp_name)}">🇯🇵 JP</span>'
                )
            if sg_name:
                badges.append(
                    f'<span class="badge badge-sg" title="{html.escape(sg_name)}">🇸🇬 SG</span>'
                )
            if custom_name:
                badges.append(
                    f'<span class="badge badge-custom" title="{html.escape(custom_name)}">'
                    f"🌴 {html.escape(custom_name)}</span>"
                )

            if jp_name or sg_name or custom_name:
                parts: list[str] = []
                if jp_name:
                    parts.append(f"🇯🇵 {html.escape(jp_name)}")
                if sg_name:
                    parts.append(f"🇸🇬 {html.escape(sg_name)}")
                if custom_name:
                    parts.append(f"🌴 {html.escape(custom_name)}")
                month_notes.append(f"<li><b>{month}/{day}</b>: {' / '.join(parts)}</li>")

            badge_html = (
                "".join(badges) if badges else '<span class="badge-placeholder">&nbsp;</span>'
            )
            tds.append(
                f'<td class="{" ".join(classes)}">'
                f'<div class="day-num">{day}</div>'
                f'<div class="badges">{badge_html}</div>'
                f"</td>"
            )
        body_rows.append("<tr>" + "".join(tds) + "</tr>")

    notes_html = (
        f'<ul class="holiday-notes">{"".join(month_notes)}</ul>'
        if month_notes
        else '<div class="holiday-notes-empty">No holidays / leave</div>'
    )

    return f"""
    <section class="month-card">
      <div class="month-title">{html.escape(month_title)}</div>
      <table class="cal-table">
        <thead><tr>{th_html}</tr></thead>
        <tbody>{"".join(body_rows)}</tbody>
      </table>
      {notes_html}
    </section>
    """


def build_html_document(
    start_year: int = 2026,
    start_month: int = 12,
    months_count: int = 6,
    custom_events: dict[str, str] | None = None,
    title: str = "JP & SG Holidays / Leave Calendar",
) -> str:
    today = date.today()
    month_pairs = _iter_months(start_year, start_month, months_count)
    years = {y for y, _ in month_pairs}

    jp_holidays, sg_holidays = _get_holiday_maps(years)
    custom_map = _normalize_custom_events(custom_events)

    cards_html = "\n".join(
        _build_month_card(y, m, today, jp_holidays, sg_holidays, custom_map)
        for y, m in month_pairs
    )

    end_y, end_m = month_pairs[-1]
    period_label = f"{start_year}年{start_month}月 – {end_y}年{end_m}月"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <style>
    :root {{
      --bg: #2e3440;
      --surface: #3b4252;
      --header: #434c5e;
      --border: #4c566a;
      --text: #eceff4;
      --muted: #b0bac9;
      --jp-bg: #4a353b;
      --jp-fg: #ffd6de;
      --sg-bg: #2f4354;
      --sg-fg: #cbe7ff;
      --both-bg: #3b4a3e;
      --both-fg: #d8f5dc;
      --custom-bg: #4f442b;
      --custom-fg: #ffecb3;
      --today-bg: #264653;
      --today-ring: #88c0d0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 20px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      background-color: var(--bg);
      color: var(--text);
    }}
    .page-header {{
      margin-bottom: 16px;
    }}
    .page-header h1 {{
      margin: 0 0 6px 0;
      font-size: 20px;
      color: var(--text);
    }}
    .meta {{
      font-size: 13px;
      color: var(--muted);
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      align-items: center;
    }}
    .legend-item {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }}
    .swatch {{
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 2px;
      border: 1px solid var(--border);
    }}
    .swatch-jp {{ background: var(--jp-bg); }}
    .swatch-sg {{ background: var(--sg-bg); }}
    .swatch-both {{ background: var(--both-bg); }}
    .swatch-custom {{ background: var(--custom-bg); }}
    .swatch-today {{
      background: var(--today-bg);
      border: 2px solid var(--today-ring);
    }}
    .calendar-grid {{
      display: flex;
      flex-direction: row;
      flex-wrap: wrap;
      gap: 16px;
      align-items: flex-start;
    }}
    .month-card {{
      width: 330px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px;
    }}
    .month-title {{
      text-align: center;
      font-weight: 700;
      font-size: 14px;
      margin-bottom: 8px;
      color: var(--text);
    }}
    .cal-table {{
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
      text-align: center;
    }}
    .cal-table th {{
      background: var(--header);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 5px 2px;
      font-size: 11px;
    }}
    .day-cell {{
      height: 56px;
      vertical-align: top;
      padding: 4px 2px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
    }}
    .day-cell.empty {{
      background: rgba(46, 52, 64, 0.45);
    }}
    .day-cell.hol-jp {{
      background: var(--jp-bg);
      color: var(--jp-fg);
    }}
    .day-cell.hol-sg {{
      background: var(--sg-bg);
      color: var(--sg-fg);
    }}
    .day-cell.hol-both {{
      background: var(--both-bg);
      color: var(--both-fg);
    }}
    .day-cell.custom-day {{
      background: var(--custom-bg);
      color: var(--custom-fg);
    }}
    .day-cell.today {{
      background: var(--today-bg);
      box-shadow: inset 0 0 0 2px var(--today-ring);
    }}
    .day-num {{
      font-size: 11px;
      font-weight: 700;
      line-height: 1.2;
    }}
    .day-cell.today .day-num {{
      color: #88c0d0;
    }}
    .badges {{
      margin-top: 3px;
      display: flex;
      flex-direction: column;
      gap: 2px;
      align-items: center;
    }}
    .badge {{
      font-size: 9px;
      font-weight: 700;
      padding: 1px 4px;
      border-radius: 3px;
      line-height: 1.15;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .badge-today {{
      background: #88c0d0;
      color: #1f2430;
    }}
    .badge-jp {{
      background: rgba(191, 97, 106, 0.35);
      color: var(--jp-fg);
    }}
    .badge-sg {{
      background: rgba(129, 161, 193, 0.35);
      color: var(--sg-fg);
    }}
    .badge-custom {{
      background: rgba(235, 203, 139, 0.32);
      color: var(--custom-fg);
    }}
    .badge-placeholder {{
      font-size: 9px;
      line-height: 1.15;
    }}
    .holiday-notes {{
      margin: 8px 0 0 0;
      padding-left: 16px;
      font-size: 11px;
      color: var(--text);
    }}
    .holiday-notes li {{
      margin-bottom: 3px;
    }}
    .holiday-notes-empty {{
      margin-top: 8px;
      font-size: 11px;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <header class="page-header">
    <h1>🗓️ {html.escape(title)} ({html.escape(period_label)})</h1>
    <div class="meta">
      <span>Today: <b>{today.isoformat()}</b></span>
      <span class="legend-item"><span class="swatch swatch-today"></span>Today</span>
      <span class="legend-item"><span class="swatch swatch-jp"></span>🇯🇵 Japan</span>
      <span class="legend-item"><span class="swatch swatch-sg"></span>🇸🇬 Singapore</span>
      <span class="legend-item"><span class="swatch swatch-both"></span>🇯🇵🇸🇬 Both</span>
      <span class="legend-item"><span class="swatch swatch-custom"></span>🌴 Annual Leave / Custom</span>
    </div>
  </header>
  <main class="calendar-grid">
    {cards_html}
  </main>
</body>
</html>
"""


def export_holiday_calendar_html(
    output_path: str | Path = DEFAULT_OUTPUT_PATH,
    start_year: int = 2026,
    start_month: int = 12,
    months_count: int = 6,
    custom_events: dict[str, str] | None = None,
) -> Path:
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    html_str = build_html_document(
        start_year=start_year,
        start_month=start_month,
        months_count=months_count,
        custom_events=custom_events,
    )
    out_file.write_text(html_str, encoding="utf-8")
    return out_file


if __name__ == "__main__":
    saved = export_holiday_calendar_html(output_path=DEFAULT_OUTPUT_PATH)
    print(f"Saved HTML calendar to: {saved}")
