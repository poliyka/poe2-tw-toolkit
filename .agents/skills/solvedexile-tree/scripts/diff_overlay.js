// Injected into app.solvedexile.com: draws green boxes around added passives and red boxes around
// removed passives, following the tree camera every frame. Local to this tab; a reload removes it.
// Input: { added: [{id, label}], removed: [{id, label}] }
(cfg) => {
  const D = window.__seTreeDebug;
  if (!D || typeof D.getNodeTarget !== "function") return { ok: false, reason: "tree debug API missing" };
  if (window.__p2bDiff) { cancelAnimationFrame(window.__p2bDiff.raf); window.__p2bDiff.layer.remove(); }

  document.getElementById("p2b-diff-style")?.remove();
  {
    const st = document.createElement("style");
    st.id = "p2b-diff-style";
    st.textContent = `
      .p2b-diff-layer { position: fixed; pointer-events: none; z-index: 2147483000; overflow: hidden; }
      .p2b-box { position: absolute; box-sizing: border-box; border: 3px solid; border-radius: 6px;
                 transform: translate(-50%, -50%); }
      .p2b-add { border-color: #22c55e; box-shadow: 0 0 0 2px rgba(0,0,0,.6), 0 0 14px 3px rgba(34,197,94,.85); }
      .p2b-del { border-color: #ef4444; border-style: dashed;
                 box-shadow: 0 0 0 2px rgba(0,0,0,.6), 0 0 14px 3px rgba(239,68,68,.85); }
      .p2b-tag { position: absolute; left: 50%; bottom: 100%; transform: translate(-50%, -3px);
                 font: 700 11px/1.2 system-ui, "Microsoft JhengHei", sans-serif; white-space: nowrap;
                 padding: 1px 5px; border-radius: 4px; color: #fff; text-shadow: 0 1px 1px #000; }
      .p2b-add .p2b-tag { background: rgba(21,128,61,.92); }
      .p2b-del .p2b-tag { background: rgba(185,28,28,.92); }
      .p2b-legend { position: absolute; left: 10px; bottom: 10px; padding: 6px 10px; border-radius: 6px;
                    background: rgba(10,12,16,.88); color: #e5e7eb; border: 1px solid #374151;
                    font: 600 12px/1.5 system-ui, "Microsoft JhengHei", sans-serif; }
      .p2b-legend i { display: inline-block; width: 12px; height: 12px; margin: 0 6px -2px 0;
                      border: 3px solid; border-radius: 3px; }
      .p2b-legend .g { border-color: #22c55e; } .p2b-legend .r { border-color: #ef4444; border-style: dashed; }
    `;
    document.head.appendChild(st);
  }

  const layer = document.createElement("div");
  layer.className = "p2b-diff-layer";
  layer.dataset.p2bDiff = "1";
  const legend = document.createElement("div");
  legend.className = "p2b-legend";
  legend.innerHTML = `<div><i class="g"></i>新增 ${cfg.added.length} 個天賦</div><div><i class="r"></i>移除 ${cfg.removed.length} 個天賦</div>`;
  layer.appendChild(legend);

  const items = [
    ...cfg.added.map((n) => ({ ...n, cls: "p2b-add" })),
    ...cfg.removed.map((n) => ({ ...n, cls: "p2b-del" })),
  ].map((n) => {
    const box = document.createElement("div");
    box.className = `p2b-box ${n.cls}`;
    box.dataset.nodeId = n.id;
    if (n.label) { const t = document.createElement("span"); t.className = "p2b-tag"; t.textContent = n.label; box.appendChild(t); }
    layer.appendChild(box);
    return { ...n, box };
  });
  document.body.appendChild(layer);

  const state = { layer, raf: 0, missing: [] };
  const tick = () => {
    const c = document.querySelector("[role=tabpanel] canvas[data-tree-stage]") || document.querySelector("[role=tabpanel] canvas");
    if (!c || !c.isConnected) { layer.style.display = "none"; state.raf = requestAnimationFrame(tick); return; }
    const host = c.parentElement.getBoundingClientRect();   // visible tree viewport
    const r = c.getBoundingClientRect();
    const k = r.width / c.width;                             // canvas backing px -> CSS px
    Object.assign(layer.style, { display: "block", left: `${host.left}px`, top: `${host.top}px`, width: `${host.width}px`, height: `${host.height}px` });
    state.missing = [];
    for (const it of items) {
      let t = null; try { t = D.getNodeTarget(it.id); } catch { t = null; }
      if (!t) { it.box.style.display = "none"; state.missing.push(it.id); continue; }
      const side = Math.max(18, (t.size || 50) * (t.scale || 0.08) * 2 * k + 8);
      Object.assign(it.box.style, { display: "block", left: `${r.left - host.left + t.x * k}px`, top: `${r.top - host.top + t.y * k}px`, width: `${side}px`, height: `${side}px` });
    }
    state.raf = requestAnimationFrame(tick);
  };
  tick();
  window.__p2bDiff = state;
  return { ok: true, boxes: items.length, missing: state.missing };
}
