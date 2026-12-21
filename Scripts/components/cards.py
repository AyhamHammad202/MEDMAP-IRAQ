import pandas as pd
import streamlit as st

def render_metrics(row: pd.Series, fields: dict[str, tuple[str, str]]) -> None:
    metrics = [
        (label, f"{row[field]}{unit}")
        for field, (label, unit) in fields.items()
        if field in row and pd.notna(row[field])
    ]
    if metrics:
        for column, (label, value) in zip(st.columns(len(metrics)), metrics):
            column.metric(label, value, border=True)

