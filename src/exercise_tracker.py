from datetime import date
from pathlib import Path
import calendar
import pandas as pd
import ipywidgets as widgets
from IPython.display import display, clear_output, HTML


MORNING_EXERCISES = ["Stretching", "Plank Training"]
NIGHT_EXERCISES = ["Squat Training", "Journaling"]


def _get_csv_file() -> Path:
    notebook_dir = Path.cwd()
    csv_file = notebook_dir.parent / "outputs" / "exercise.csv"
    csv_file.parent.mkdir(parents=True, exist_ok=True)
    if not csv_file.exists():
        csv_file.write_text("Date,TimeOfDay,Exercise\n", encoding="utf-8")
    return csv_file


def load_data() -> pd.DataFrame:
    csv_file = _get_csv_file()
    if csv_file.exists():
        df = pd.read_csv(csv_file)
        if not df.empty and "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"]).dt.date
            if "TimeOfDay" not in df.columns:
                df["TimeOfDay"] = "Morning"
            else:
                df["TimeOfDay"] = df["TimeOfDay"].fillna("Morning")
            return df[["Date", "TimeOfDay", "Exercise"]]
    return pd.DataFrame(columns=["Date", "TimeOfDay", "Exercise"])


def calculate_streak(df: pd.DataFrame) -> int:
    if df.empty:
        return 0
    unique_dates = sorted(df["Date"].dropna().unique(), reverse=True)
    if not unique_dates:
        return 0

    today = date.today()
    yesterday = today - pd.Timedelta(days=1).to_pytimedelta()

    if unique_dates[0] != today and unique_dates[0] != yesterday:
        return 0

    streak = 0
    expected = unique_dates[0]
    for d in unique_dates:
        if d == expected:
            streak += 1
            expected = expected - pd.Timedelta(days=1).to_pytimedelta()
        else:
            break
    return streak


# セル間連携用の共有エリア
_calendar_output = widgets.Output(layout=widgets.Layout(height="auto", overflow="visible"))


def _build_day_status_map(df: pd.DataFrame) -> dict[date, set[str]]:
    status_map: dict[date, set[str]] = {}
    if df.empty:
        return status_map
    for _, row in df.dropna(subset=["Date"]).iterrows():
        d = row["Date"]
        tod = str(row.get("TimeOfDay", "Morning"))
        status_map.setdefault(d, set()).add(tod)
    return status_map


def _shift_month(year: int, month: int, delta_months: int) -> tuple[int, int]:
    month_index = (year * 12 + (month - 1)) + delta_months
    new_year = month_index // 12
    new_month = (month_index % 12) + 1
    return new_year, new_month


def _build_single_month_table(
    year: int,
    month: int,
    status_map: dict[date, set[str]],
    today: date,
) -> str:
    sun_cal = calendar.Calendar(firstweekday=calendar.SUNDAY)
    cal = sun_cal.monthdayscalendar(year, month)
    month_label = f"{month}, {year}"

    headers = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    th_html = "".join(
        f'<th style="padding: 5px 4px; border: 1px solid #5c677d; font-size: 11px; '
        f'background-color: #3b4252; color: #eceff4;">{h}</th>'
        for h in headers
    )

    rows_html = ""
    for week in cal:
        rows_html += "<tr>"
        for day in week:
            if day == 0:
                rows_html += (
                    '<td style="padding: 6px 4px; border: 1px solid #5c677d; '
                    'background-color: #2e3440; height: 46px;"></td>'
                )
            else:
                target_date = date(year, month, day)
                periods = status_map.get(target_date, set())
                has_morning = "Morning" in periods
                has_night = "Night" in periods

                if has_morning and has_night:
                    badge_text = "🌅🌙"
                    cell_bg = "#e6f4ea"
                    fg_color = "#137333"
                elif has_morning:
                    badge_text = "🌅"
                    cell_bg = "#fff8e1"
                    fg_color = "#8a5300"
                elif has_night:
                    badge_text = "🌙"
                    cell_bg = "#e8f0fe"
                    fg_color = "#174ea6"
                else:
                    badge_text = "&nbsp;"
                    cell_bg = "#ffffff"
                    fg_color = "#222222"

                is_today = target_date == today
                border_style = "2px solid #00a8e8" if is_today else "1px solid #5c677d"
                day_weight = "bold" if (has_morning or has_night or is_today) else "normal"

                rows_html += (
                    f'<td style="padding: 5px 4px; border: {border_style}; '
                    f'background-color: {cell_bg}; color: {fg_color}; '
                    f'height: 46px; width: 38px; vertical-align: top;">'
                    f'<div style="font-size:11px; font-weight:{day_weight}; color:{fg_color};">'
                    f"{day}</div>"
                    f'<div style="font-size:10px; line-height:1.1; margin-top:2px; color:{fg_color};">'
                    f"{badge_text}</div>"
                    f"</td>"
                )
        rows_html += "</tr>"

    return f"""
    <div style="flex: 0 0 auto; width: 280px; background-color: #2e3440; color: #eceff4;
                border-radius: 6px; padding: 8px; box-sizing: border-box;">
        <div style="text-align: center; font-weight: bold; font-size: 13px;
                    margin-bottom: 6px; color: #eceff4; background-color: #2e3440;">
            {month_label}
        </div>
        <table style="border-collapse: collapse; text-align: center; width: 100%; table-layout: fixed;">
            <thead>
                <tr>
                    {th_html}
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
    </div>
    """


def render_calendar(df: pd.DataFrame | None = None, months_count: int = 3) -> None:
    if df is None:
        df = load_data()

    status_map = _build_day_status_map(df)
    today = date.today()
    cur_year, cur_month = today.year, today.month

    month_pairs = [
        _shift_month(cur_year, cur_month, -offset)
        for offset in range(months_count - 1, -1, -1)
    ]

    months_html = "".join(
        _build_single_month_table(y, m, status_map, today) for y, m in month_pairs
    )

    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 100%; margin-top: 10px;
                height: auto; background-color: #2e3440; color: #eceff4;
                padding: 10px; border-radius: 8px; box-sizing: border-box;">
        <div style="display: flex; flex-direction: row; flex-wrap: nowrap; align-items: flex-start;
                    gap: 14px; overflow-x: auto; padding-bottom: 4px;">
            {months_html}
        </div>
    </div>
    """

    with _calendar_output:
        clear_output(wait=True)
        display(HTML(html))


def show_calendar(months_count: int = 3) -> None:
    render_calendar(months_count=months_count)
    display(_calendar_output)


def _create_routine_box(
    time_of_day: str,
    title: str,
    exercises: list[str],
    button_label: str,
    button_style: str,
    csv_file: Path,
    today_str: str,
    status_area: widgets.Output,
):
    checkboxes = [widgets.Checkbox(value=False, description=ex) for ex in exercises]
    note_input = widgets.Text(
        placeholder=f"{time_of_day} note",
        layout=widgets.Layout(width="140px"),
    )
    submit_btn = widgets.Button(
        description=button_label,
        button_style=button_style,
        layout=widgets.Layout(width="190px"),
    )

    def on_submit(b):
        selected = [cb.description for cb in checkboxes if cb.value]
        if not selected:
            with status_area:
                clear_output(wait=True)
                print(f"⚠️ Please select at least one {time_of_day} exercise!")
            return

        exercise_str = " / ".join(selected)
        note = note_input.value.strip()
        if note:
            exercise_str += f" ({note})"

        new_row = pd.DataFrame(
            [[today_str, time_of_day, exercise_str]],
            columns=["Date", "TimeOfDay", "Exercise"],
        )

        df = load_data()
        if not df.empty:
            mask = ~((df["Date"] == date.today()) & (df["TimeOfDay"] == time_of_day))
            df = df[mask]

        df = pd.concat([df, new_row], ignore_index=True)
        df["Date"] = pd.to_datetime(df["Date"]).dt.date
        df.to_csv(csv_file, index=False)

        with status_area:
            clear_output(wait=True)
            print(f"🎉 {time_of_day} routine logged! ({exercise_str})")

        render_calendar(df)

    submit_btn.on_click(on_submit)

    return widgets.VBox(
        [
            widgets.HTML(f"<h4 style='margin: 4px 0; color: #eceff4;'>{title}</h4>"),
            widgets.VBox(checkboxes),
            widgets.HBox([note_input, submit_btn]),
        ],
        layout=widgets.Layout(
            padding="10px",
            margin="4px",
            width="310px",
        ),
    )


def show_tracker() -> None:
    csv_file = _get_csv_file()
    today_str = date.today().strftime("%Y-%m-%d")
    status_area = widgets.Output(layout=widgets.Layout(height="auto", overflow="visible"))

    morning_box = _create_routine_box(
        time_of_day="Morning",
        title="🌅 Morning Routine",
        exercises=MORNING_EXERCISES,
        button_label="☀️ Log Morning",
        button_style="warning",
        csv_file=csv_file,
        today_str=today_str,
        status_area=status_area,
    )

    night_box = _create_routine_box(
        time_of_day="Night",
        title="🌙 Night Routine",
        exercises=NIGHT_EXERCISES,
        button_label="🌜 Log Night",
        button_style="info",
        csv_file=csv_file,
        today_str=today_str,
        status_area=status_area,
    )

    main_container = widgets.VBox(
        [
            widgets.HTML(f"<h3 style='color: #eceff4;'>🏋️ Daily Exercise Check-in ({today_str})</h3>"),
            widgets.HBox([morning_box, night_box]),
            status_area,
        ],
        layout=widgets.Layout(height="auto", overflow="visible"),
    )

    display(main_container)
