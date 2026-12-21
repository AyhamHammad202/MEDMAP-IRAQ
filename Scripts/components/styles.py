import base64
import json
from functools import lru_cache
from pathlib import Path

import streamlit as st


@lru_cache
def street_print():
    """Draw Baghdad's main roads and clinic locations from the same data as the map."""
    root = Path(__file__).resolve().parents[1]
    roads = json.loads((root / 'assets/roads.json').read_text())
    clinics = json.loads((root / 'data/clinics_clean.json').read_text())
    def xy(lat, lon):
        return round(235 + (lon - 44.37) * 1140), round(152 - (lat - 33.32) * 1360)
    lines = ''.join('M' + ' '.join('%d,%d' % xy(*pt) for pt in line) for line in roads)
    points = set(xy(c['latitude'], c['longitude']) for c in clinics if c.get('latitude') and c.get('longitude'))
    dots = ''.join(f'<circle cx="{x}" cy="{y}" r="1.7"/>' for x,y in sorted(points))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 470 310"><path d="{lines}" stroke="#5ca7ad" fill="none" stroke-width=".9"/><g fill="#9af7d8">{dots}</g></svg>'
    return base64.b64encode(svg.encode()).decode()


def load_styles():
    css = Path(__file__).with_name("dashboard.css").read_text()
    st.html("<style>" + css.replace("STREET_PRINT", street_print()) + "</style>")
