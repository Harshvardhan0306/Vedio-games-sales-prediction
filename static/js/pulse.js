const el = id => document.getElementById(id);
const motionOff = matchMedia("(prefers-reduced-motion: reduce)");
const tones = ["#33d6bf","#689fff","#c091ff","#ffb552"];
const regions = ["North America","Europe","Japan","Rest of world"];
const themeInk = () => getComputedStyle(document.documentElement).getPropertyValue("--text").trim();

function showBattle(games){
  const sorted=[...games].sort((a,b)=>b.Global_Sales-a.Global_Sales);
  const winners=sorted.filter(g=>g.Global_Sales===sorted[0].Global_Sales);
  el("compare-title").textContent="Global lead · "+winners.map(g=>g.Name+" ("+g.Platform+")").join(" & ");
  const list=el("compare-table-wrap");
  list.replaceChildren();
  games.forEach((g,i)=>{
    const tag=document.createElement("span");
    tag.className="pill";
    tag.style.borderColor=tones[i];
    tag.textContent=g.Name+" ("+g.Platform+") "+formatSales(g.Global_Sales);
    list.append(tag);
  });
  const keys=["NA_Sales","EU_Sales","JP_Sales","Other_Sales"];
  const labels=games.map(g=>g.Name+" ("+g.Platform+")");
  explainChart("compare-region-bars","Regional comparison",
    "Each color represents one selected release. Compare bars within a region to see which release sold more there. Heights are millions of copies. The global leader can differ from the regional leaders.",
    keys.map((key,i)=>regions[i]+": "+peakLabel(labels,games.map(g=>g[key]))).join(" "));
  SalesCharts.compareRegionsBar("compare-region-bars",games);
}

function decorateCover(card,game){
  const cover=document.createElement("div");
  cover.className="cover";
  const seed=Array.from(game.Name+game.Platform).reduce((n,c)=>(Math.imul(n,31)+c.codePointAt(0))>>>0,17);
  let state=seed;
  const rand=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
  const hue=seed%360;
  cover.style.setProperty("--hue",hue);
  // All drawing coordinates come from the title seed. User text stays in text nodes.
  const sun=180+rand()*95;
  const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join("");
  const stars=repeat(42,()=>`<circle cx="${rand()*320}" cy="${rand()*90}" r="${rand()+.2}" fill="white" opacity=".6"/>`);
  const skyline=repeat(23,i=>{
    const h=10+rand()*48;
    return `<rect x="${i*14}" y="${110-h}" width="14" height="${h}"/><path stroke="hsl(${hue} 90% 70%)" stroke-dasharray="2 4" d="M${i*14+4} ${114-h}V108"/>`;
  });
  const mountains=repeat(11,i=>`<path d="M${i*35-60} 112l60 -${rand()*64+14}L${i*35+58} 112Z" fill="hsl(${hue} 44% ${10+rand()*14}%)"/>`);
  const city=["Racing","Sports","Shooter","Simulation","Fighting"].includes(game.Genre);
  cover.innerHTML=`<svg aria-hidden="true" viewBox="0 0 320 160" preserveAspectRatio="xMidYMid slice">
    ${stars}<circle cx="${sun}" cy="72" r="43" fill="#ffe4a3"/>
    ${repeat(7,i=>`<path d="M${sun-45} ${70+i*5}h90" stroke="hsl(${hue} 70% 55%)" stroke-width="${1+i*.48}"/>`)}
    <g fill="#10142c">${city?skyline:mountains}<rect y="109" width="320" height="51"/></g>
    <g stroke="hsl(${hue} 95% 72%)" opacity=".55">
    ${repeat(19,i=>`<path d="M160 109L${i*54-326} 160"/>`)}
    ${repeat(7,i=>`<path d="M0 ${110+i*i*1.35}h320"/>`)}
    </g></svg>`;
  const badge=document.createElement("span");
  badge.textContent=(game.Rank?"#"+game.Rank+" / ":"")+game.Platform;
  const title=document.createElement("b");
  title.textContent=game.Name;
  cover.append(title,badge);
  card.prepend(cover);
  return cover;
}

function predictions(){
  const form=el("predict-form");
  let saved=JSON.parse(localStorage.getItem("pulseForecasts")||"[]");
  const card=el("prediction-contributions-card");
  function render(){
    localStorage.setItem("pulseForecasts",JSON.stringify(saved));
    const list=el("recent-predictions-list");
    el("clear-recent-predictions").hidden=!saved.length;
    list.textContent=saved.length?"":"Your recent predictions appear here for quick replay.";
    saved.forEach(record=>{
      const btn=document.createElement("button");
      btn.type="button";
      btn.className="btn btn-ghost btn-sm";
      btn.textContent=record.inputs.Name+" · "+record.inputs.Platform+" · "+formatSales(record.score);
      btn.onclick=()=>{
        for(const [key,value] of Object.entries(record.inputs))form.elements[key].value=value;
        form.requestSubmit();
      };
      list.append(btn);
    });
  }
  render();
  el("clear-recent-predictions").onclick=()=>{saved=[];render();};
  window.addEventListener("prediction:reset",()=>card.hidden=true);
  window.addEventListener("prediction:complete",({detail:d})=>{
    const inputs=d.request;
    saved=[{inputs,score:d.prediction},...saved.filter(r=>JSON.stringify(r.inputs)!==JSON.stringify(inputs))].slice(0,5);
    render();
    card.hidden=!d.contributions.length;
    el("forecast-effects").replaceChildren(...d.contributions.map(item=>{
      const li=document.createElement("li");
      const copies=Math.round(item.effect*1e6);
      li.textContent=item.label+" "+copies.toLocaleString("en-US",{signDisplay:"exceptZero"})+" copies";
      return li;
    }));
    const c=d.context;
    if(!c)return;
    const info=document.createElement("div");
    info.className="scenarios";
    const rate=c.sample>=20?`<b>${(100*c.hits/c.sample).toFixed(1)}%</b> of ${c.sample} other releases in this genre on this platform reached 1M copies. This is a historical rate, not an individual probability.`:"Too few comparable releases to report a million-copy rate.";
    info.innerHTML=`<p>${rate}</p><h3>Try a different release</h3><p class="hint">Change one detail to see a new estimate.</p>`;
    c.options.forEach(o=>{
      const btn=document.createElement("button");
      btn.className="btn btn-sm btn-ghost";
      btn.textContent=o.field+" · "+o.value+" → "+formatSales(o.score);
      btn.onclick=()=>{
        for(const [key,value] of Object.entries(inputs))form.elements[key].value=value;
        form.elements[o.field].value=o.value;
        form.requestSubmit();
      };
      info.append(btn);
    });
    el("predict-result").append(info);
  });
}

function exportReport(){
  const rows=[[document.title]];
  const add=(...cells)=>rows.push(cells);
  if(window.OVERVIEW_CHARTS){const top=window.OVERVIEW_CHARTS.top_games;add(...Object.keys(top[0]));top.forEach(g=>add(...Object.values(g)));}
  document.querySelectorAll("main .kpi, main .market-row, main .podium, main .race, main .scenarios, #predict-result").forEach(n=>add(...n.innerText.split("\n")));
  document.querySelectorAll("main table").forEach(t=>{
    add(t.closest("section")?.querySelector("h3")?.innerText||"Table");
    for(const row of t.rows)if(!row.hidden)add(...[...row.cells].filter(c=>!c.hidden).map(c=>c.innerText));
  });
  document.querySelectorAll("main .js-plotly-plot").forEach(chart=>{
    for(const trace of chart.data||[]){
      const labels=trace.labels||trace.x;
      const values=trace.values||trace.y;
      if(!labels||!values||trace.z)continue;
      add(chart.id,trace.name||"");
      labels.forEach((label,i)=>add(label,values[i]));
    }
  });
  const csv=rows.map(row=>row.map(v=>{
    const s=String(v??"");
    return '"'+(typeof v==="string"&&/^\s*[=+@-]/.test(s)?"'":"")+s.replaceAll('"','""')+'"';
  }).join(",")).join("\r\n");
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob(["\ufeff",csv],{type:"text/csv;charset=utf-8"}));
  link.download="Game Pulse-"+(location.pathname.slice(1)||"overview")+".csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}

function toolsMenu(){
  const panel=document.createElement("dialog");
  panel.className="card game-pop tools-panel";
  panel.innerHTML=`<form method="dialog"><button class="btn btn-ghost">Close</button></form>
  <h2>Workspace</h2><p>Switch themes with the toolbar icon. Dark → Light → Cyberpunk.</p>
  <button class="btn btn-primary" id="present">Presentation mode</button>
  <button class="btn btn-ghost" id="pdf">Print / Save PDF</button>
  <button class="btn btn-ghost" id="csv">Export page CSV</button><a class="btn btn-ghost" href="/catalog.csv">Full catalog CSV</a>
  <p>Ctrl + K · Find a page<br>Alt + 1–7 · Open a section<br>Escape · Leave presentation</p>`;
  document.body.append(panel);
  el("tools").onclick=()=>panel.showModal();
  el("pdf").onclick=()=>{panel.close();window.print();};
  el("csv").onclick=()=>{panel.close();exportReport();};
  function present(on){
    document.body.classList.toggle("presenting",on);
    window.dispatchEvent(new Event("resize"));
  }
  el("present").onclick=async()=>{
    panel.close();
    if(document.fullscreenElement)return document.exitFullscreen();
    if(document.body.classList.contains("presenting"))return present(false);
    present(true);
    try{await document.documentElement.requestFullscreen();}catch{showToast("Presentation layout enabled");}
  };
  document.addEventListener("fullscreenchange",()=>present(!!document.fullscreenElement));
  document.addEventListener("keydown",e=>{
    if(e.key==="Escape")present(false);
    if(e.altKey&&/^[1-7]$/.test(e.key))location.assign(CMD_PAGES.find(p=>p.key===e.key).path);
  });
}

document.addEventListener("DOMContentLoaded",()=>{
  toolsMenu();
  if(el("predict-form")){
    predictions();
    if(new URLSearchParams(location.search).get("compare")==="1")el("predict-model").value="Compare all models";
  }

  if(!motionOff.matches)document.querySelectorAll(".kpi .value").forEach(node=>{
    const text=node.textContent.trim();
    const number=parseFloat(text.replaceAll(",",""));
    if(!Number.isFinite(number))return;
    const start=performance.now();
    function tick(now){
      const t=Math.min(1,Math.max(0,(now-start)/680));
      node.textContent=t===1?text:text.replace(/[\d,.]+/,(number*(1-(1-t)**3)).toLocaleString("en-US",{maximumFractionDigits:Number.isInteger(number)?0:2}));
      if(t<1)requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  });
});

