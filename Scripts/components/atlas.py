"""Shared map renderer with packaged Leaflet and a local Baghdad road layer."""
import json
from functools import lru_cache
from pathlib import Path

import pandas as pd
from utils.data_loader import PROJECT_ROOT, STUDENT_RESULTS, load_csv
from utils.configuration import POPULATION_POINTS_PATH

ASSETS = PROJECT_ROOT / "assets"


@lru_cache
def map_head():
    lib = ASSETS / "leaflet"
    css = (lib / "leaflet.css").read_text()
    js = (lib / "leaflet.js").read_text()
    roads = (ASSETS / "roads.json").read_text()
    common = Path(__file__).with_name("atlas.js").read_text()
    return f"<style>{css}</style><script>{js}\n</script><script>const roads={roads};\n{common}</script>"


def analytic_map(kind, selected="All"):
    markers = []
    zones = {}
    if kind == "access":
        frame = pd.read_csv(PROJECT_ROOT / POPULATION_POINTS_PATH)
        if selected != "All":
            zone = {"High access":"High Accessibility","Moderate access":"Moderate Accessibility","No route":"Unreachable"}[selected]
            frame = frame[frame.accessibility_level == zone]
        for p in frame.itertuples():
            minutes = p.nearest_health_center_minutes
            value = f"{minutes:.1f} min" if pd.notna(minutes) and minutes < float("inf") else "No route"
            color = {"High Accessibility": "#008579", "Moderate Accessibility": "#cb7b04"}.get(p.accessibility_level, "#c63758")
            markers.append([p.latitude, p.longitude, color, f"{p.accessibility_level} · {value} · {p.estimated_population:,.0f} residents"])
        path = PROJECT_ROOT / STUDENT_RESULTS / "accessibility_zones.json"
        if path.exists():
            zones = json.loads(path.read_text(encoding="utf-8-sig"))
    else:
        for name, field, unit, color in (("weather", "temperature", "°C", "#00776f"), ("air_quality", "pm2_5", "µg/m³ PM2.5", "#b04f12")):
            frame = load_csv(f"data/{name}.csv")
            if frame is None or frame.empty:
                continue
            for _, row in frame.drop_duplicates(["latitude", "longitude"], keep="last").iterrows():
                markers.append([row.latitude, row.longitude, color, f"{name.replace('_',' ').title()} · {row[field]} {unit}"])
    data = json.dumps([markers, zones, kind == "access"], allow_nan=False).replace("<", "\\u003c")
    return """<!doctype html><html><head><meta charset="utf-8">""" + map_head() + """
    <style>body{margin:0}#map{height:100vh;border-radius:18px}.leaflet-tooltip{font:600 12px system-ui;white-space:normal;min-width:125px}</style></head>
    <body><div id="map"></div><script>
    const [points,zones,coverage]=""" + data + """;
    const map=makeMap(false);
    const group=L.featureGroup().addTo(map);
    for(const [lat,lon,color,label] of points){
      const dot=L.circleMarker([lat,lon],{radius:coverage?3.4:10,fillColor:color,fillOpacity:coverage?.72:1,color:"white",weight:coverage?.35:3}).addTo(group);
      dot.bindTooltip(label,{permanent:!coverage,direction:coverage?'auto':'top',offset:[0,-7]});
      dot.on('click',()=>dot.openTooltip());
    }
    if(points.length)map.fitBounds(group.getBounds(),{padding:[35,60],maxZoom:12});
    const overlays={};
    Object.entries(zones).forEach(([name,ring],i)=>{
      const poly=L.polygon(ring,{color:['#243f78','#754db2','#b04f12'][i],weight:3,fillOpacity:.07,interactive:false});
      overlays[name.replaceAll('_',' ')]=poly;
      if(i===0)poly.addTo(map);
    });
    if(Object.keys(overlays).length)L.control.layers({},overlays,{collapsed:innerWidth<560,position:'topright'}).addTo(map);
    </script></body></html>"""
