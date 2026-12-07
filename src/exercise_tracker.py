from datetime import datetime, date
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


def render_calendar(df: pd.DataFrame | None = None) -> None:
    if df is None:
        df = load_data()

    status_map = _build_day_status_map(df)
    streak = calculate_streak(df)

    now = datetime.now()
    year, month = now.year, now.month

    sun_cal = calendar.Calendar(firstweekday=calendar.SUNDAY)
    cal = sun_cal.monthdayscalendar(year, month)
    month_name = calendar.month_name[month]

    headers = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    th_html = "".join(
        f'<th style="padding: 8px; border: 1px solid #ddd;">{h}</th>' for h in headers
    )

    rows_html = ""
    for week in cal:
        rows_html += "<tr>"
        for day in week:
            if day == 0:
                rows_html += (
                    '<td style="padding: 10px; border: 1px solid #ddd; '
                    'background-color: #fafafa;"></td>'
                )
            else:
                target_date = date(year, month, day)
                periods = status_map.get(target_date, set())
                has_morning = "Morning" in periods
                has_night = "Night" in periods

                if has_morning and has_night:
                    bg_color = "#e6f4ea"
                    badge_html = (
                        "<span style='display:inline-block; color:#137333; "
                        "font-size:11px; font-weight:bold;'>🌅🌙 Both Done</span>"
                    )
                elif has_morning:
                    bg_color = "#fff8e1"
                    badge_html = (
                        "<span style='display:inline-block; color:#b06000; "
                        "font-size:11px; font-weight:bold;'>🌅 Morning</span>"
                    )
                elif has_night:
                    bg_color = "#e8f0fe"
                    badge_html = (
                        "<span style='display:inline-block; color:#1967d2; "
                        "font-size:11px; font-weight:bold;'>🌙 Night</span>"
                    )
                else:
                    bg_color = "#ffffff"
                    badge_html = ""

                day_num_html = (
                    f"<b>{day}</b>" if (has_morning or has_night) else f"<span style='color:#888;'>{day}</span>"
                )
                text_content = f"{day_num_html}<br>{badge_html}" if badge_html else day_num_html

                rows_html += (
                    f'<td style="padding: 8px; border: 1px solid #ddd; '
                    f'background-color: {bg_color}; height: 62px; vertical-align: top;">'
                    f"{text_content}</td>"
                )
        rows_html += "</tr>"

    html = f"""
    <div style="font-family: Arial, sans-serif; max-width: 640px; margin-top: 10px; height: auto;">
        <h4 style="margin-bottom: 6px; color: #333;">📅 {month_name} {year} - Morning & Night Calendar</h4>
        <div style="margin-bottom: 8px; font-size: 14px; color: #444;">
            🔥 Current Streak: <b>{streak}</b> days in a row
        </div>
        <div style="margin-bottom: 10px; font-size: 12px; color: #666;">
            Legend: 🌅 Morning only &nbsp;|&nbsp; 🌙 Night only &nbsp;|&nbsp; 🌅🌙 Both completed
        </div>
        <table style="width: 100%; border-collapse: collapse; text-align: center; font-size: 14px;">
            <thead>
                <tr style="background-color: #f2f2f2; color: #555;">
                    {th_html}
                </tr>
            </thead>
            <tbody>
                {rows_html}
            </tbody>
        </table>
    </div>
    """

    with _calendar_output:
        clear_output(wait=True)
        display(HTML(html))


def show_calendar() -> None:
    render_calendar()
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
            # 同じ日・同じ時間帯（Morning または Night）の記録だけを更新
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
            widgets.HTML(f"<h4 style='margin: 4px 0;'>{title}</h4>"),
            widgets.VBox(checkboxes),
            widgets.HBox([note_input, submit_btn]),
        ],
        layout=widgets.Layout(
            border="1px solid #e0e0e0",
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
            widgets.HTML(f"<h3>🏋️ Daily Exercise Check-in ({today_str})</h3>"),
            widgets.HBox([morning_box, night_box]),
            status_area,
        ],
        layout=widgets.Layout(height="auto", overflow="visible"),
    )

    display(main_container)
