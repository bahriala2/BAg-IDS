#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Template HTML du dashboard AgBC-IDS (chaine en variable HTML_TEMPLATE)."""

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AgBC-IDS — Centre d'opérations</title>
<script src="chart.umd.js"></script>
<style>
  :root{
    --bg:#0d1117; --panel:#151b24; --panel2:#1b232e; --line:#243040;
    --ink:#e6edf3; --muted:#8b97a7; --dim:#5a6573;
    --amber:#f0883e; --amber-soft:#3a2a1a;
    --crit:#f85149; --crit-soft:#3a1d1d;
    --ok:#3fb950; --ok-soft:#19311f;
    --cyan:#39c5cf;
    --mono:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace;
    --sans:'Segoe UI',system-ui,-apple-system,sans-serif;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:var(--bg);color:var(--ink);font-family:var(--sans);
    line-height:1.5;padding:0 0 60px}
  .wrap{max-width:1280px;margin:0 auto;padding:0 24px}

  /* Header */
  header{border-bottom:1px solid var(--line);background:linear-gradient(
    180deg,#0f151d,transparent);padding:22px 0 18px;margin-bottom:28px;
    position:sticky;top:0;z-index:10;backdrop-filter:blur(6px)}
  .hdr{display:flex;align-items:center;justify-content:space-between;gap:20px}
  .brand{display:flex;align-items:center;gap:14px}
  .logo{width:34px;height:34px;border:1.5px solid var(--amber);border-radius:7px;
    display:grid;place-items:center;font-family:var(--mono);font-weight:700;
    color:var(--amber);font-size:13px;letter-spacing:-1px}
  h1{font-size:17px;font-weight:600;letter-spacing:.2px}
  h1 small{display:block;font-size:11px;color:var(--muted);font-weight:400;
    letter-spacing:.4px;text-transform:uppercase;margin-top:2px}
  .live{display:flex;align-items:center;gap:8px;font-family:var(--mono);
    font-size:12px;color:var(--muted)}
  .dot{width:8px;height:8px;border-radius:50%;background:var(--ok);
    box-shadow:0 0 0 0 rgba(63,185,80,.6);animation:pulse 2.4s infinite}
  @keyframes pulse{0%{box-shadow:0 0 0 0 rgba(63,185,80,.5)}
    70%{box-shadow:0 0 0 7px rgba(63,185,80,0)}100%{box-shadow:0 0 0 0 transparent}}

  /* KPI row */
  .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:26px}
  .kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;
    padding:16px 18px;position:relative;overflow:hidden}
  .kpi::before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;
    background:var(--amber)}
  .kpi.crit::before{background:var(--crit)}
  .kpi.ok::before{background:var(--ok)}
  .kpi .label{font-size:11px;color:var(--muted);text-transform:uppercase;
    letter-spacing:.6px;margin-bottom:8px}
  .kpi .val{font-family:var(--mono);font-size:30px;font-weight:600;
    letter-spacing:-1px;line-height:1}
  .kpi .sub{font-size:11px;color:var(--dim);margin-top:6px;font-family:var(--mono)}
  .kpi .val.crit{color:var(--crit)} .kpi .val.ok{color:var(--ok)}
  .kpi .val.amber{color:var(--amber)}

  /* Grid panels */
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:18px}
  .panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;
    padding:18px 20px}
  .panel h2{font-size:12px;text-transform:uppercase;letter-spacing:.7px;
    color:var(--muted);margin-bottom:16px;display:flex;align-items:center;gap:8px}
  .panel h2::before{content:'';width:4px;height:13px;background:var(--amber);
    border-radius:2px}
  .chart-box{position:relative;height:240px}

  /* Blockchain visual (signature element) */
  .chain{display:flex;flex-direction:column;gap:0}
  .block{background:var(--panel2);border:1px solid var(--line);border-radius:8px;
    padding:12px 14px;position:relative;margin-bottom:22px}
  .block:last-child{margin-bottom:0}
  .block::after{content:'';position:absolute;left:24px;bottom:-22px;width:2px;
    height:22px;background:linear-gradient(var(--amber),transparent)}
  .block:last-child::after{display:none}
  .block .top{display:flex;justify-content:space-between;align-items:center;
    margin-bottom:8px}
  .tag{font-family:var(--mono);font-size:11px;padding:2px 8px;border-radius:4px;
    font-weight:600}
  .tag.t2{background:var(--amber-soft);color:var(--amber)}
  .tag.t3{background:#2a2440;color:#a98fff}
  .tag.t4{background:var(--crit-soft);color:var(--crit)}
  .tag.t1{background:var(--ok-soft);color:var(--ok)}
  .block .time{font-family:var(--mono);font-size:11px;color:var(--dim)}
  .hashline{font-family:var(--mono);font-size:11px;color:var(--muted);
    display:flex;align-items:center;gap:7px;margin-top:5px;word-break:break-all}
  .hashline .k{color:var(--dim);flex-shrink:0}
  .hashline .h{color:var(--cyan)}
  .hashline .h.prev{color:var(--dim)}
  .meta-row{display:flex;gap:16px;flex-wrap:wrap;margin-top:8px;
    font-family:var(--mono);font-size:11px}
  .meta-row span{color:var(--muted)}
  .meta-row b{color:var(--ink);font-weight:600}

  /* Table */
  table{width:100%;border-collapse:collapse;font-size:13px}
  th{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.5px;
    color:var(--muted);padding:8px 10px;border-bottom:1px solid var(--line);
    font-weight:600}
  td{padding:9px 10px;border-bottom:1px solid var(--panel2);
    font-family:var(--mono);font-size:12px}
  tr:last-child td{border-bottom:none}
  .pill{padding:2px 8px;border-radius:10px;font-size:11px;font-weight:600}
  .pill.atk{background:var(--crit-soft);color:var(--crit)}
  .chk{color:var(--ok)} .chk.no{color:var(--crit)}

  .full{grid-column:1 / -1}
  .foot{text-align:center;color:var(--dim);font-size:11px;margin-top:30px;
    font-family:var(--mono)}
  .empty{color:var(--dim);font-style:italic;padding:30px;text-align:center;
    font-family:var(--mono);font-size:12px}
  @media(max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}
    .grid{grid-template-columns:1fr}}
</style>
</head>
<body>
"""

HTML_TEMPLATE += r"""
<header><div class="wrap hdr">
  <div class="brand">
    <div class="logo">ABC</div>
    <div><h1>AgBC-IDS<small>Agentic Blockchain Intrusion Detection</small></h1></div>
  </div>
  <div class="live"><span class="dot"></span><span id="ts">—</span></div>
</div></header>

<div class="wrap">
  <div class="kpis" id="kpis"></div>

  <div class="grid">
    <div class="panel"><h2>Détections par classe d'attaque</h2>
      <div class="chart-box"><canvas id="chClass"></canvas></div></div>
    <div class="panel"><h2>Réponses par palier (Tier)</h2>
      <div class="chart-box"><canvas id="chTier"></canvas></div></div>
  </div>

  <div class="grid">
    <div class="panel"><h2>Poids des modèles (consensus pondéré)</h2>
      <div class="chart-box"><canvas id="chWeights"></canvas></div></div>
    <div class="panel"><h2>Registre blockchain — chaîne d'intégrité</h2>
      <div class="chain" id="chain"></div></div>
  </div>

  <div class="panel full"><h2>Journal des décisions certifiées</h2>
    <div id="tableWrap"></div></div>

  <div class="foot">AgBC-IDS — M. A. E. Bahri · ISITCom, Université de Sousse ·
    Données lues depuis logs/ledger.jsonl &amp; dashboard_events.jsonl</div>
</div>

<script>
const DATA = __DATA__;
const K = DATA.kpis, CH = DATA.chain, LED = DATA.ledger, EV = DATA.events;
const C = {ink:'#e6edf3',muted:'#8b97a7',amber:'#f0883e',crit:'#f85149',
  ok:'#3fb950',cyan:'#39c5cf',line:'#243040',violet:'#a98fff'};

document.getElementById('ts').textContent =
  new Date().toLocaleString('fr-FR');

/* ---- KPI cards ---- */
const kpiBox = document.getElementById('kpis');
const chainOk = CH.intact;
const cards = [
  {label:'Détections certifiées', val:K.total_detections, cls:'amber'},
  {label:'Confiance moyenne',
    val:(K.avg_confidence*100).toFixed(1)+'%', cls:'',
    sub:K.n_confidences+' décisions'},
  {label:'Escalades critiques', val:K.approvals_pending,
    cls:K.approvals_pending>0?'crit':'ok', card:K.approvals_pending>0?'crit':'ok',
    sub:'Tier 4 — validation humaine'},
  {label:'Chaîne blockchain', val:chainOk?'INTÈGRE':'ROMPUE',
    cls:chainOk?'ok':'crit', card:chainOk?'ok':'crit',
    sub:CH.total+' blocs · '+CH.broken_links+' liens rompus'},
];
kpiBox.innerHTML = cards.map(c=>`
  <div class="kpi ${c.card||''}">
    <div class="label">${c.label}</div>
    <div class="val ${c.cls||''}">${c.val}</div>
    <div class="sub">${c.sub||''}</div>
  </div>`).join('');

Chart.defaults.color = C.muted;
Chart.defaults.font.family = "Consolas, monospace";
Chart.defaults.font.size = 11;

/* ---- Détections par classe ---- */
const bc = K.by_class||{};
new Chart(document.getElementById('chClass'),{
  type:'bar',
  data:{labels:Object.keys(bc),
    datasets:[{data:Object.values(bc),backgroundColor:C.amber,
      borderRadius:4,barThickness:26}]},
  options:{plugins:{legend:{display:false}},
    scales:{x:{grid:{display:false}},
      y:{grid:{color:C.line},ticks:{stepSize:1},beginAtZero:true}},
    responsive:true,maintainAspectRatio:false}
});

/* ---- Réponses par tier ---- */
const bt = K.by_tier||{};
const tierColors = Object.keys(bt).map(n=>
  n.includes('Human')||n.includes('4')?C.crit:
  n.includes('VLAN')||n.includes('3')?C.violet:
  n.includes('Block')||n.includes('2')?C.amber:C.ok);
new Chart(document.getElementById('chTier'),{
  type:'doughnut',
  data:{labels:Object.keys(bt),
    datasets:[{data:Object.values(bt),backgroundColor:tierColors,
      borderColor:'#151b24',borderWidth:2}]},
  options:{plugins:{legend:{position:'right',
    labels:{boxWidth:10,padding:10,font:{size:10}}}},
    cutout:'62%',responsive:true,maintainAspectRatio:false}
});

/* ---- Poids des modèles ---- */
const aw = K.avg_weights||{};
new Chart(document.getElementById('chWeights'),{
  type:'bar',
  data:{labels:Object.keys(aw).map(k=>k.toUpperCase()),
    datasets:[{data:Object.values(aw),
      backgroundColor:[C.cyan,C.amber,C.violet,C.ok],
      borderRadius:4,barThickness:34}]},
  options:{indexAxis:'y',plugins:{legend:{display:false}},
    scales:{x:{grid:{color:C.line},beginAtZero:true,max:1},
      y:{grid:{display:false}}},
    responsive:true,maintainAspectRatio:false}
});

/* ---- Blockchain chain visual ---- */
const chainBox = document.getElementById('chain');
const tierClass = c => c>=4?'t4':c===3?'t3':c===2?'t2':'t1';
const evByHash = {};
EV.forEach(e=>{ if(e.block_hash) evByHash[e.block_hash]=e; });
const shown = LED.slice(-5).reverse();
if(shown.length===0){ chainBox.innerHTML='<div class="empty">Aucun bloc. Lancez le pipeline.</div>'; }
else chainBox.innerHTML = shown.map(b=>{
  const ev = evByHash[b.block_hash]||{};
  const tier = ev.tier||'';
  const tn = ev.tier_name||'';
  const sh = h => h? h.slice(0,12)+'…'+h.slice(-6):'—';
  return `<div class="block">
    <div class="top">
      <span class="tag ${tier?tierClass(tier):'t1'}">${tn||b.decision}</span>
      <span class="time">${b.iso_time||''}</span>
    </div>
    <div class="meta-row">
      <span>classe <b>${b.decision}</b></span>
      <span>conf <b>${(b.confidence*100||0).toFixed(0)}%</b></span>
      <span>src <b>${b.src_ip||'?'}</b></span>
    </div>
    <div class="hashline"><span class="k">block</span>
      <span class="h">${sh(b.block_hash)}</span></div>
    <div class="hashline"><span class="k">prev&nbsp;</span>
      <span class="h prev">${sh(b.prev_hash)}</span></div>
  </div>`;
}).join('');

/* ---- Table ---- */
const tw = document.getElementById('tableWrap');
if(LED.length===0){ tw.innerHTML='<div class="empty">Aucune décision enregistrée.</div>'; }
else {
  const rows = LED.slice(-15).reverse().map(b=>{
    const ev = evByHash[b.block_hash]||{};
    const ck = b.checks||{};
    const all = ck.quorum_ok&&ck.confidence_ok&&ck.hash_ok;
    return `<tr>
      <td>${b.iso_time||''}</td>
      <td><span class="pill atk">${b.decision}</span></td>
      <td>${((b.confidence||0)*100).toFixed(1)}%</td>
      <td>${b.src_ip||'?'}</td>
      <td>${ev.tier_name||'—'}</td>
      <td class="chk ${all?'':'no'}">${all?'✓ certifié':'✗ rejeté'}</td>
      <td title="${b.block_hash||''}">${(b.block_hash||'').slice(0,16)}…</td>
    </tr>`;
  }).join('');
  tw.innerHTML = `<table><thead><tr>
    <th>Horodatage</th><th>Classe</th><th>Confiance</th><th>Source</th>
    <th>Réponse</th><th>Endossement</th><th>Block hash</th>
    </tr></thead><tbody>${rows}</tbody></table>`;
}
</script>
</body></html>
"""
