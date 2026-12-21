from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


PRIMARY = "#007d75"
TURQUOISE = "#3866a0"
COLORS = [PRIMARY, TURQUOISE, "#c7791f", "#A25383"]


def _style(figure: go.Figure) -> go.Figure:
    figure.update_layout(
        plot_bgcolor="white", paper_bgcolor="white", bargap=.32, barcornerradius=5,
        hoverlabel={"bgcolor":"#102f41","font_color":"white"},
        font={"color": "#29364D"}, title_font={"color": "#103848"},
        xaxis={"gridcolor": "#ECEAF4"}, yaxis={"gridcolor": "#ECEAF4"},
        margin={"t": 55, "r": 20, "b": 50, "l": 55},
    )
    return figure


def bar_chart(frame: pd.DataFrame, x: str, y: str, title: str) -> go.Figure:
    return _style(px.bar(
        frame, x=x, y=y, title=title, color_discrete_sequence=[PRIMARY],
        labels={x: x.replace("_", " ").title(), y: title},
    ))


def line_chart(
    frame: pd.DataFrame, x: str, y: str, title: str, group: str | None = None,
) -> go.Figure:
    return _style(px.line(
        frame, x=x, y=y, title=title, markers=len(frame)<50, color=group,
        color_discrete_sequence=COLORS,
        labels={x: x.replace("_", " ").title(), y: title},
    ))


def comparison_chart(frame: pd.DataFrame, metric: str, label: str) -> go.Figure:
    if frame["scenario"].is_unique:
        return bar_chart(frame, "scenario", metric, label)
    hover = [field for field in ("clinic_id", "time") if field in frame]
    return _style(px.scatter(
        frame, x="scenario", y=metric, color="scenario", title=label,
        hover_data=hover, color_discrete_sequence=COLORS,
        labels={"scenario": "Scenario", metric: label},
    ))


def grouped_bar(frame: pd.DataFrame, x: str, series: dict[str, str], title: str,
                *, horizontal: bool = False, stacked: bool = False, colors: list[str] | None = None) -> go.Figure:
    """Bars for several columns of one frame; `series` maps a column to its legend name."""
    palette = colors or COLORS
    figure = go.Figure()
    for index, (column, name) in enumerate(series.items()):
        values = frame[column]
        figure.add_bar(
            x=values if horizontal else frame[x], y=frame[x] if horizontal else values, name=name,
            orientation="h" if horizontal else "v", marker_color=palette[index % len(palette)],
            hovertemplate="%{y}: %{x:.1f}<extra>" + name + "</extra>" if horizontal
            else "%{x}: %{y:.1f}<extra>" + name + "</extra>",
        )
    figure.update_layout(
        title=title, barmode="stack" if stacked else "group", legend={"orientation": "h", "y": -0.2},
        bargap=0.25,
    )
    return _style(figure)
