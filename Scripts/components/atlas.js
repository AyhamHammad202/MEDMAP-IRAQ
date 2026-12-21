function makeMap(ar) {
  const m=L.map('map',{preferCanvas:true,scrollWheelZoom:true}).setView([33.315,44.366],12);
  const el=m.getContainer();
  el.style.background='#e8f1f0';
  m.attributionControl.addAttribution('© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>');
  const pane=m.createPane('localRoads');
  pane.style.zIndex=190;
  pane.style.pointerEvents='none';
  L.polyline(roads,{pane:'localRoads',color:'#95aeb7',weight:1.6,interactive:false}).addTo(m);
  const notice=L.control({position:'bottomleft'});
  notice.onAdd=()=>{
    const n=L.DomUtil.create('div');
    n.style.cssText='background:white;color:#143848;padding:5px 9px;border-radius:8px;font:600 12px system-ui';
    n.textContent=ar?'شبكة الطرق المحلية':'Local road network';
    return n;
  };
  notice.addTo(m);
  const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19});
  tiles.on('tileload',()=>notice.remove()).on('tileerror',()=>notice.addTo(m)).addTo(m);
  new ResizeObserver(()=>m.invalidateSize({pan:false})).observe(el);
  return m;
}
