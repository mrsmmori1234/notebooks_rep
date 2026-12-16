from pathlib import Path
import html
import pandas as pd
import ipywidgets as widgets
from IPython.display import display


COLUMNS = ["Item", "Location", "Count"]


def _get_csv_file() -> Path:
    notebook_dir = Path.cwd()
    csv_file = notebook_dir.parent / "outputs" / "food_stock.csv"
    csv_file.parent.mkdir(parents=True, exist_ok=True)
    if not csv_file.exists():
        csv_file.write_text(",".join(COLUMNS) + "\n", encoding="utf-8")
    return csv_file


def load_data() -> pd.DataFrame:
    csv_file = _get_csv_file()
    if csv_file.exists():
        df = pd.read_csv(csv_file)
        if not df.empty:
            for col in COLUMNS:
                if col not in df.columns:
                    df[col] = ""
            df["Item"] = df["Item"].astype(str).str.strip()
            df["Location"] = df["Location"].astype(str).str.strip()
            df["Count"] = pd.to_numeric(df["Count"], errors="coerce").fillna(0).astype(int)
            df = df[df["Item"] != ""]
            return df[COLUMNS].reset_index(drop=True)
    return pd.DataFrame(columns=COLUMNS)


def _save_data(df: pd.DataFrame) -> None:
    csv_file = _get_csv_file()
    df[COLUMNS].to_csv(csv_file, index=False, encoding="utf-8")


def show_stock() -> None:
    msg_widget = widgets.HTML(value="")
    rows_box = widgets.VBox([])

    item_input = widgets.Text(
        placeholder="Item",
        layout=widgets.Layout(width="250px"),
    )
    loc_dd = widgets.Dropdown(
        options=["Freezer", "Fridge"],
        value="Freezer",
        layout=widgets.Layout(width="105px"),
    )
    count_input = widgets.IntText(
        value=1,
        min=0,
        layout=widgets.Layout(width="75px"),
    )
    add_btn = widgets.Button(
        description="Add / Update",
        button_style="success",
        layout=widgets.Layout(width="120px"),
    )

    def _set_msg(text: str, color: str = "#eceff4") -> None:
        msg_widget.value = (
            f"<div style='font-size: 12px; color: {color}; margin: 4px 0;'>{html.escape(text)}</div>"
        )

    def _change_count(idx: int, delta: int) -> None:
        df = load_data()
        if idx < 0 or idx >= len(df):
            return
        new_val = max(0, int(df.loc[idx, "Count"]) + delta)
        df.loc[idx, "Count"] = new_val
        _save_data(df)
        _refresh_list(df)
        _set_msg(f"Updated: [{df.loc[idx, 'Location']}] {df.loc[idx, 'Item']} -> {new_val}")

    def _remove_row(idx: int) -> None:
        df = load_data()
        if idx < 0 or idx >= len(df):
            return
        removed_item = df.loc[idx, "Item"]
        df = df.drop(index=idx).reset_index(drop=True)
        _save_data(df)
        _refresh_list(df)
        _set_msg(f"Removed: {removed_item}")

    def _refresh_list(df: pd.DataFrame | None = None) -> None:
        if df is None:
            df = load_data()

        if df.empty:
            rows_box.children = [
                widgets.HTML(
                    "<div style='padding: 6px; color: #d8dee9; font-size: 13px;'>"
                    "No stock items yet.</div>"
                )
            ]
            return

        row_widgets = []
        for idx, row in df.iterrows():
            name = html.escape(str(row["Item"]))
            loc = html.escape(str(row["Location"]))
            cnt = int(row["Count"])

            label = widgets.HTML(
                f"<div style='width: 260px; padding: 4px 6px; "
                f"color: #eceff4; font-size: 13px;'>"
                f"<b>[{loc}]</b> {name} : <b style='color: #a3be8c;'>{cnt}</b>"
                f"</div>"
            )
            minus_btn = widgets.Button(
                description="-",
                layout=widgets.Layout(width="36px", height="28px"),
            )
            plus_btn = widgets.Button(
                description="+",
                layout=widgets.Layout(width="36px", height="28px"),
            )
            del_btn = widgets.Button(
                description="×",
                button_style="danger",
                layout=widgets.Layout(width="36px", height="28px"),
            )

            minus_btn.on_click(lambda _, i=idx: _change_count(i, -1))
            plus_btn.on_click(lambda _, i=idx: _change_count(i, 1))
            del_btn.on_click(lambda _, i=idx: _remove_row(i))

            row_widgets.append(
                widgets.HBox(
                    [label, minus_btn, plus_btn, del_btn],
                    layout=widgets.Layout(align_items="center", margin="2px 0"),
                )
            )

        rows_box.children = row_widgets

    def on_add(_) -> None:
        try:
            name = item_input.value.strip()
            if not name:
                _set_msg("⚠️ Please enter an item name.", color="#ebcb8b")
                return

            loc = loc_dd.value
            cnt = max(0, int(count_input.value or 0))

            df = load_data()
            mask = (df["Item"] == name) & (df["Location"] == loc)
            if mask.any():
                df.loc[mask, "Count"] = cnt
                action = "Updated"
            else:
                new_row = pd.DataFrame([[name, loc, cnt]], columns=COLUMNS)
                df = pd.concat([df, new_row], ignore_index=True)
                action = "Added"

            _save_data(df)
            item_input.value = ""
            count_input.value = 1
            _refresh_list(df)
            _set_msg(f"✅ {action}: [{loc}] {name} = {cnt}", color="#a3be8c")
        except Exception as e:
            _set_msg(f"❌ Error: {e}", color="#bf616a")

    add_btn.on_click(on_add)

    add_bar = widgets.HBox([item_input, loc_dd, count_input, add_btn])
    container = widgets.VBox(
        [
            add_bar,
            msg_widget,
            rows_box,
        ],
        layout=widgets.Layout(height="auto", overflow="visible"),
    )

    display(container)
    _refresh_list()
