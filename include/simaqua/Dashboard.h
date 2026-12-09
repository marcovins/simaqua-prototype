#pragma once

namespace simaqua::web {

inline constexpr char kDashboardHtml[] = R"HTML(
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#0b2d45">
  <title>SIMAQUA</title>
  <style>
    :root{color-scheme:dark;--bg:#071923;--card:#0d2a39;--line:#1d4a5d;--text:#e9f6fa;--muted:#91afba;--cyan:#33c6d8;--blue:#4e9fee;--ok:#42d392;--warn:#ffbd59;--bad:#ff6b6b}
    *{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 90% 0,#123d50 0,transparent 28rem),var(--bg);color:var(--text);font:15px/1.45 system-ui,sans-serif}
    header,main{width:min(1120px,calc(100% - 28px));margin:auto}header{display:flex;align-items:center;justify-content:space-between;padding:24px 0 15px;border-bottom:1px solid var(--line)}
    .brand{display:flex;gap:12px;align-items:center}.drop{width:38px;height:46px;background:linear-gradient(160deg,var(--cyan),var(--blue));border-radius:55% 45% 60% 40% / 70% 60% 40% 30%;transform:rotate(12deg)}
    h1{font-size:20px;margin:0;letter-spacing:.12em}.subtitle,.muted{color:var(--muted)}.subtitle{font-size:12px}.status{padding:7px 11px;border-radius:99px;font-weight:750;background:#173d4d}
    main{padding:20px 0 38px}.hero{display:grid;grid-template-columns:1.25fr .75fr;gap:16px}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:12px}
    .card{background:linear-gradient(145deg,rgba(17,54,70,.97),rgba(9,35,48,.97));border:1px solid var(--line);border-radius:16px;padding:17px;box-shadow:0 14px 40px #0003}.label{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}.value{font-size:27px;font-weight:760;margin-top:7px}.unit{font-size:13px;color:var(--muted)}
    .tank-wrap{display:grid;grid-template-columns:95px 1fr;gap:20px;align-items:center}.tank{height:178px;border:3px solid #7db6c7;border-radius:12px 12px 20px 20px;position:relative;overflow:hidden;background:#06151c}.water{position:absolute;left:0;right:0;bottom:0;height:0;background:linear-gradient(#35c8dcaa,#277be0dd);transition:height .8s}.water:before{content:"";position:absolute;left:-20%;right:-20%;top:-7px;height:14px;background:#59d4e1;border-radius:50%}
    .tank-info .value{font-size:42px}.state-list{display:grid;gap:9px;margin-top:13px}.row{display:flex;justify-content:space-between;border-bottom:1px solid #ffffff12;padding-bottom:8px}
    canvas{width:100%;height:210px;background:#071b26;border-radius:10px;margin-top:12px}.control{display:flex;gap:10px;align-items:center;margin-top:14px}.control input{min-width:0;flex:1;padding:11px;border:1px solid var(--line);border-radius:9px;background:#061923;color:var(--text)}button{border:0;border-radius:9px;padding:11px 15px;font-weight:750;cursor:pointer;background:var(--cyan);color:#05232d}button.off{background:#284b58;color:var(--text)}button:disabled{opacity:.45;cursor:not-allowed}.notice{min-height:22px;color:var(--muted);margin-top:8px}
    .ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}
    @media(max-width:760px){.hero,.grid{grid-template-columns:1fr 1fr}.tank-card,.chart-card{grid-column:1/-1}}
    @media(max-width:480px){.grid{grid-template-columns:1fr}.hero{grid-template-columns:1fr}.tank-wrap{grid-template-columns:78px 1fr}.tank{height:145px}header{align-items:flex-start}.status{font-size:11px}}
  </style>
</head>
<body>
  <header><div class="brand"><div class="drop"></div><div><h1>SIMAQUA</h1><div class="subtitle">monitoramento local de reservatórios</div></div></div><div id="connection" class="status warn">conectando</div></header>
  <main>
    <section class="hero">
      <article class="card tank-card"><div class="tank-wrap"><div class="tank"><div id="water" class="water"></div></div><div class="tank-info"><div class="label">Volume disponível</div><div><span id="volume" class="value">--</span> <span class="unit">L</span></div><div><span id="level">--</span>% do reservatório</div><div id="systemState" class="status" style="display:inline-block;margin-top:15px">INICIANDO</div></div></div></article>
      <article class="card"><div class="label">Controle da bomba</div><div class="state-list"><div class="row"><span>Pedido</span><strong id="pumpRequest">OFF</strong></div><div class="row"><span>Saída física</span><strong id="pumpEnabled">BLOQUEADA</strong></div><div class="row"><span>Intertravamento</span><strong id="interlock">ATIVO</strong></div></div><div class="control"><input id="token" type="password" autocomplete="current-password" placeholder="Token local"><button id="pumpOn">Ligar</button><button id="pumpOff" class="off">Desligar</button></div><div id="notice" class="notice"></div></article>
    </section>
    <section class="grid">
      <article class="card"><div class="label">Entrada</div><div><span id="inflow" class="value">--</span> <span class="unit">L/min</span></div></article>
      <article class="card"><div class="label">Saída</div><div><span id="outflow" class="value">--</span> <span class="unit">L/min</span></div></article>
      <article class="card"><div class="label">Autonomia</div><div><span id="autonomy" class="value">--</span> <span class="unit">h</span></div></article>
      <article class="card"><div class="label">Consumo acumulado</div><div><span id="consumed" class="value">--</span> <span class="unit">L</span></div><div class="muted">abastecido: <span id="supplied">--</span> L</div></article>
      <article class="card"><div class="label">Ambiente</div><div><span id="temperature" class="value">--</span> <span class="unit">°C</span></div><div class="muted"><span id="humidity">--</span>% UR</div></article>
      <article class="card"><div class="label">Alerta</div><div id="alert" class="value" style="font-size:20px">sem alertas</div></article>
      <article class="card chart-card" style="grid-column:1/-1"><div class="label">Histórico recente de nível</div><canvas id="chart" width="1000" height="210"></canvas><div class="muted">Amostras locais desta sessão • atualização a cada 2 s</div></article>
    </section>
  </main>
  <script>
    const $=id=>document.getElementById(id), history=[];
    const stateClass=s=>s==='NORMAL'?'ok':s==='VAZAMENTO_PROVAVEL'?'warn':'bad';
    function n(v,d=1){return Number.isFinite(v)?v.toFixed(d):'--'}
    function draw(){const c=$('chart'),x=c.getContext('2d'),w=c.width,h=c.height;x.clearRect(0,0,w,h);x.strokeStyle='#1d4a5d';x.lineWidth=1;for(let i=1;i<4;i++){x.beginPath();x.moveTo(0,h*i/4);x.lineTo(w,h*i/4);x.stroke()}if(history.length<2)return;x.strokeStyle='#33c6d8';x.lineWidth=4;x.beginPath();history.forEach((v,i)=>{const px=i*w/59,py=h-(v/100)*h;i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke()}
    function render(s){$('connection').textContent='online';$('connection').className='status ok';$('volume').textContent=n(s.volume_l,0);$('level').textContent=n(s.level_percent);$('water').style.height=Math.max(0,Math.min(100,s.level_percent))+'%';$('systemState').textContent=s.state;$('systemState').className='status '+stateClass(s.state);$('inflow').textContent=n(s.inflow_lpm);$('outflow').textContent=n(s.outflow_lpm);$('autonomy').textContent=n(s.autonomy_h);$('consumed').textContent=n(s.consumed_l,0);$('supplied').textContent=n(s.supplied_l,0);$('alert').textContent=s.alert||'sem alertas';$('alert').className='value '+(s.alert?'warn':'ok');$('temperature').textContent=s.environment_valid?n(s.temperature_c):'--';$('humidity').textContent=s.environment_valid?n(s.humidity_percent,0):'--';$('pumpRequest').textContent=s.pump_requested?'ON':'OFF';$('pumpEnabled').textContent=s.pump_enabled?'LIGADA':'DESLIGADA';$('pumpEnabled').className=s.pump_enabled?'ok':'';$('interlock').textContent=s.pump_requested&&!s.pump_enabled?'ATIVO':'LIBERADO';history.push(s.level_percent);if(history.length>60)history.shift();draw()}
    async function refresh(){try{const r=await fetch('/api/status',{cache:'no-store'});if(!r.ok)throw Error(r.status);render(await r.json())}catch(e){$('connection').textContent='sem conexão';$('connection').className='status bad'}}
    async function pump(enabled){const token=$('token').value;$('notice').textContent='enviando…';try{const body=new URLSearchParams({enabled:String(enabled),token});const r=await fetch('/api/pump',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body});const data=await r.json();$('notice').textContent=data.message;$('notice').className='notice '+(r.ok?'ok':'bad');await refresh()}catch(e){$('notice').textContent='falha de comunicação';$('notice').className='notice bad'}}
    $('pumpOn').onclick=()=>pump(true);$('pumpOff').onclick=()=>pump(false);refresh();setInterval(refresh,2000);
  </script>
</body>
</html>
)HTML";

}  // namespace simaqua::web
