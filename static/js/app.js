/* ==========================================================================
  Video Game Sales Prediction — Shared Application JavaScript
   ========================================================================== */

const API_BASE = "";
const CACHE = new Map();
const CACHE_TTL = 30000;

async function apiGet(path, params = {}, useCache = true) {
  const qs = new URLSearchParams(params).toString();
  const url = `${API_BASE}${path}${qs ? "?" + qs : ""}`;
  const cacheKey = url;
  if (useCache && CACHE.has(cacheKey)) {
    const { data, expiry } = CACHE.get(cacheKey);
    if (Date.now() < expiry) return data;
  }
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${path} failed: ${res.status}`);
  const data = await res.json();
  if (useCache) CACHE.set(cacheKey, { data, expiry: Date.now() + CACHE_TTL });
  return data;
}

async function apiPost(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Request failed: ${res.status}`);
  }
  return res.json();
}

function clearCache() { CACHE.clear(); }

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

function formatSales(value, digits = 2) {
  const amount = Number(value);
  return `${amount.toLocaleString("en-IN", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })}M copies`;
}

function formatOrdinalPercentile(percentile) {
  const n = Math.max(0, Math.min(100, Math.round(Number(percentile) || 0)));
  const mod100 = n % 100;
  let suffix = "th";
  if (mod100 < 11 || mod100 > 13) {
    if (n % 10 === 1) suffix = "st";
    else if (n % 10 === 2) suffix = "nd";
    else if (n % 10 === 3) suffix = "rd";
  }
  return `${n}${suffix} percentile`;
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  window.setTimeout(() => toast.remove(), 2600);
}

function initDock(){
  const dock=document.querySelector(".pulse-dock");
  if(!dock || matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  const links=[...dock.children];
  const current=dock.querySelector("[aria-current]");
  const previous=sessionStorage.getItem("pulse-route");
  if(!current)return;
  sessionStorage.setItem("pulse-route",current.id);
  const from=links.find(item=>item.id===previous);
  if(from && from!==current){
    const streak=document.createElement("b");
    streak.className="dock-streak";
    dock.append(streak);
    const offset=a=>a.offsetLeft+a.offsetWidth/2-18;
    streak.animate([
      {transform:"translateX("+offset(from)+"px)",opacity:1},
      {transform:"translateX("+((offset(from)+offset(current))/2)+"px) scaleX(2.6)",opacity:1},
      {transform:"translateX("+offset(current)+"px)",opacity:0}
    ],{duration:540,easing:"cubic-bezier(.2,.8,.2,1)"}).onfinish=()=>streak.remove();
  }
  function burst(link){
    for(let i=0;i<8;i++){
      const dot=document.createElement("b");
      dot.className="dock-spark";
      dot.style.background=["var(--cyan)","#7baeff","#bd8bff"][i%3];
      link.append(dot);
      const angle=(i+.5)*Math.PI/8;
      const distance=i%2?34:47;
      dot.animate([{transform:"scale(1.4)",opacity:1},
        {transform:"translate("+Math.cos(angle)*distance+"px,"+(-Math.sin(angle)*distance)+"px) scale(.2)",opacity:0}],
        {duration:450+i*24,easing:"ease-out"}).onfinish=()=>dot.remove();
    }
  }
  links.forEach(link=>{
    link.addEventListener("pointerenter",event=>{if(event.pointerType==="mouse")burst(link);});
    link.addEventListener("focus",()=>{if(link.matches(":focus-visible"))burst(link);});
  });
}

const CMD_PAGES = [
  {path:"/studio",label:"Market Studio",icon:"fa-earth-americas",key:"7"},
  { path: "/", label: "Overview", icon: "fa-gauge-high", key: "1" },
  { path: "/analytics", label: "Sales Analytics", icon: "fa-chart-line", key: "2" },
  { path: "/explorer", label: "Game Explorer", icon: "fa-gamepad", key: "3" },
  { path: "/predict", label: "Sales Prediction", icon: "fa-wand-magic-sparkles", key: "4" },
  { path: "/performance", label: "Model Performance", icon: "fa-microchip", key: "5" },
  { path: "/dataset", label: "Dataset Information", icon: "fa-database", key: "6" },
];

function initCommandPalette() {
  const palette = document.getElementById("cmd-palette");
  const search = document.getElementById("cmd-search");
  const results = document.getElementById("cmd-results");
  const btn = document.getElementById("cmd-palette-btn");
  if (!palette || !search) return;
  function open() { palette.classList.add("open"); search.focus(); }
  function close() { palette.classList.remove("open"); search.value = ""; results.innerHTML = ""; }
  btn?.addEventListener("click", open);
  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key === "k") {
      e.preventDefault();
      if (palette.classList.contains("open")) close(); else open();
    }
    if (e.key === "Escape" && palette.classList.contains("open")) close();
  });
  search.addEventListener("input", (e) => {
    const q = e.target.value.toLowerCase().trim();
    results.innerHTML = "";
    if (!q) return;
    const matches = CMD_PAGES.filter((p) => p.label.toLowerCase().includes(q));
    matches.forEach((p) => {
      const item = document.createElement("div");
      item.className = "cmd-item";
      item.innerHTML = `
        <div class="cmd-icon"><i class="fa-solid ${p.icon}"></i></div>
        <div class="cmd-label">${p.label}</div>
        <div class="cmd-key">${p.key}</div>
      `;
      item.addEventListener("click", () => { window.location.pathname = p.path; close(); });
      results.appendChild(item);
    });
  });
  palette.addEventListener("click", (e) => { if (e.target === palette) close(); });
}

function initKonamiEasterEgg() {
  const konami = ["ArrowUp","ArrowUp","ArrowDown","ArrowDown","ArrowLeft","ArrowRight","ArrowLeft","ArrowRight","b","a"];
  let index = 0;
  document.addEventListener("keydown", (e) => {
    if (e.key === konami[index]) { index++; if (index === konami.length) { index = 0; triggerEasterEgg(); } }
    else { index = 0; }
  });
}

function triggerEasterEgg() {
  showToast("🎮 Konami Code activated! Unlimited sales mode engaged.", "success");
  document.body.style.transition = "filter 0.5s ease";
  document.body.style.filter = "hue-rotate(90deg) saturate(1.5)";
  setTimeout(() => { document.body.style.filter = "none"; }, 3000);
}

function initParticles() {
  const canvas = document.createElement("canvas");
  canvas.className = "particle-bg";
  canvas.id = "particle-canvas";
  document.body.prepend(canvas);
  const ctx = canvas.getContext("2d");
  let width, height;
  const particles = [];
  const particleCount = 40;
  function resize() { width = canvas.width = window.innerWidth; height = canvas.height = window.innerHeight; }
  window.addEventListener("resize", resize);
  resize();
  for (let i = 0; i < particleCount; i++) {
    particles.push({ x: Math.random()*width, y: Math.random()*height, vx: (Math.random()-0.5)*0.3, vy: (Math.random()-0.5)*0.3, radius: Math.random()*2+1, alpha: Math.random()*0.3+0.1 });
  }
  canvas.style.pointerEvents="none";
  window.addEventListener("pointermove",e=>{
    for(const p of particles) if(Math.hypot(p.x-e.clientX,p.y-e.clientY)<85){
      p.vx=(p.x-e.clientX)*.008;
      p.vy=(p.y-e.clientY)*.008;
    }
  });
  let previousFrame = -Infinity;
  function animate(now=performance.now()) {
    if(now-previousFrame<48){requestAnimationFrame(animate);return;}
    previousFrame=now;
    ctx.clearRect(0,0,width,height);
    particles.forEach((p) => {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > width) p.vx *= -1;
      if (p.y < 0 || p.y > height) p.vy *= -1;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.radius, 0, Math.PI*2);
      ctx.fillStyle = `rgba(61, 214, 198, ${p.alpha})`;
      ctx.fill();
    });
    requestAnimationFrame(animate);
  }
  animate();
  const mmq = window.matchMedia("(prefers-reduced-motion: reduce)");
  if (mmq.matches) canvas.style.display = "none";
  mmq.addEventListener("change", (e) => { canvas.style.display = e.matches ? "none" : "block"; });
}

function initAnalytics() {
  // Analytics page
  const analyticsRoot = document.getElementById("analytics-root");
  if (analyticsRoot) {
    const form = document.getElementById("analytics-filters");
    const count = document.getElementById("analytics-count");
    const filters = new URLSearchParams(location.search);
    for (const key of ["genre","platform"]) if(filters.has(key)) form.elements[key].value=filters.get(key);
    const pill = document.getElementById("analytics-publisher-pill");
    pill.hidden = !filters.has("publisher");
    pill.textContent = filters.get("publisher");
    let displayedCount = 0;
    let activeRequest = 0;
    let countFrame = 0;

    function animateCount(target) {
      cancelAnimationFrame(countFrame);
      const start = displayedCount;
      const startedAt = performance.now();
      const duration = 450;
      function frame(now) {
        const progress = Math.min((now - startedAt) / duration, 1);
        const eased = 1 - (1 - progress) ** 3;
        const current = Math.round(start + (target - start) * eased);
        displayedCount = current;
        count.textContent = `${current.toLocaleString()} games`;
        if (progress < 1) countFrame = requestAnimationFrame(frame);
        else displayedCount = target;
      }
      countFrame = requestAnimationFrame(frame);
    }

    async function refreshAnalytics() {
      const requestId = ++activeRequest;
      const params = new URLSearchParams(new FormData(form));
      ["platform", "genre"].forEach((k) => {
        if (!params.get(k)) params.delete(k);
      });
      if(filters.has("publisher")) params.set("publisher",filters.get("publisher"));
      params.set("include_unknown",form.elements.include_unknown.checked?"1":"0");
      const res = await fetch(`/api/analytics?${params.toString()}`);
      const data = await res.json();
      if (requestId !== activeRequest) return;
      window.ANALYTICS_CURRENT_DATA = data;
      window.dispatchEvent(new CustomEvent("sales:update",{detail:data}));
      animateCount(data.count);
      document.getElementById("filtered-sales").textContent =
        formatSales(data.kpis.total_global_sales) + " globally";
      SalesCharts.publisherBar(
        "a-publisher", data.publisher.labels, data.publisher.values, data.publisher.counts
      );
      const pairs=document.getElementById("sales-pairs");
      pairs.parentElement.parentElement.scrollTop=0;
      pairs.replaceChildren();
      if (!data.landscape.length) {
        pairs.innerHTML='<tr><td colspan="3">No matching releases. Try resetting the filters.</td></tr>';
      }
      for(const row of [...data.landscape].sort((a,b)=>b.sales-a.sales)){
        const tr=pairs.insertRow();
        const button=document.createElement("button");
        button.type="button";
        button.className="btn btn-sm btn-ghost";
        button.textContent=row.Platform+" · "+row.Genre;
        button.onclick=()=>{
          form.elements.platform.value=row.Platform;
          form.elements.genre.value=row.Genre;
          refreshAnalytics();
        };
        tr.insertCell().append(button);
        for(const value of [row.games.toLocaleString(),formatSales(row.sales)]){
          const cell=tr.insertCell();
          cell.className="num";
          cell.textContent=value;
        }
      }
    }

    document.getElementById("analytics-reset").addEventListener("click", () => {
      form.reset();
      filters.delete("publisher");
      pill.hidden=true;
      history.replaceState(null,"",location.pathname);
      form.elements.year_min.value = form.elements.year_min.min;
      form.elements.year_max.value = form.elements.year_max.max;
      form.elements.platform.value = "";
      form.elements.genre.value = "";
      refreshAnalytics();
    });
    form.addEventListener("change", refreshAnalytics);
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      refreshAnalytics();
    });
    refreshAnalytics();
  }

}

function initExplorer() {
  // Explorer page
  const explorerRoot = document.getElementById("explorer-root");
  if (explorerRoot) {
    let page = 1;
    let sortBy = "Global_Sales";
    let sortDir = "desc";
    const form = document.getElementById("explorer-filters");
    const tbody = document.querySelector("#games-table tbody");
    const meta = document.getElementById("explorer-meta");

    const byId = id => document.getElementById(id);
    const favorites = new Set(JSON.parse(localStorage.getItem("favoriteRanks") || "[]"));
    const selected = new Map();
    const grid = byId("explorer-grid");
    const publisher = byId("publisher-search");
    const choices = document.createElement("datalist");
    choices.id="publisher-options";
    choices.replaceChildren(...window.ALL_PUBLISHERS.map(name=>new Option(name,name)));
    publisher.after(choices);
    publisher.setAttribute("list",choices.id);
    let requestId=0, rows=[], timer;
    function renderRows(){
      tbody.innerHTML="";
      grid.innerHTML="";
      rows.forEach(r=>{
        const tr=tbody.insertRow();
        const star=document.createElement("button");
        star.type="button";
        star.className="favorite";
        star.textContent=favorites.has(r.Rank)?"★":"☆";
        star.setAttribute("aria-label","Favorite "+r.Name);
        star.setAttribute("aria-pressed",favorites.has(r.Rank));
        star.onclick=()=>{
          if(favorites.has(r.Rank)) favorites.delete(r.Rank);
          else favorites.add(r.Rank);
          localStorage.setItem("favoriteRanks",JSON.stringify([...favorites]));
          if(byId("explorer-favorites-only").checked) loadGames();
          else renderRows();
        };
        tr.insertCell().append(star);
        const check=document.createElement("input");
        check.type="checkbox";
        check.setAttribute("aria-label","Compare "+r.Name);
        check.checked=selected.has(r.Rank);
        check.disabled=!check.checked && selected.size>=4;
        check.onchange=()=>{
          if(check.checked) selected.set(r.Rank,r);
          else selected.delete(r.Rank);
          renderRows();
        };
        tr.insertCell().append(check);
        for(const key of ["Name","Platform","Year","Genre","Publisher"]) tr.insertCell().textContent=r[key]??"—";
        for(const key of ["NA","EU","Global"]){
          const cell=tr.insertCell();
          cell.className="num";
          cell.textContent=r[key+"_Sales"].toFixed(2);
        }
        const card=document.createElement("article");
        card.className="card";
        card.innerHTML=`<h3>${escapeHTML(r.Name)}</h3><p>${r.Platform} · ${r.Year??"—"} · ${r.Genre}</p><strong>${formatSales(r.Global_Sales)}</strong>`;
        decorateCover(card,r);
        const forecast=document.createElement("a");
        forecast.className="btn btn-sm btn-ghost";
        forecast.href="/predict?rank="+r.Rank;
        forecast.textContent="Forecast ↗";
        card.append(forecast);
        grid.append(card);
      });
      grid.dispatchEvent(new Event("covers:rendered"));
      if(!rows.length){
        tbody.insertRow().insertCell().colSpan=10;
        tbody.rows[0].cells[0].textContent=grid.textContent="No games match these filters.";
      }
      byId("compare-tray").hidden=!selected.size;
      byId("compare-tray-pills").textContent=[...selected.values()].map(r=>r.Name).join(" · ");
      byId("open-compare-btn").disabled=selected.size<2;
      byId("open-compare-btn").textContent="Compare ("+selected.size+"/4)";
    }
    async function loadGames(){
      const id=++requestId;
      const params=new URLSearchParams(new FormData(form));
      params.set("include_unknown",form.elements.include_unknown.checked?"1":"0");
      params.set("publisher",publisher.value.trim());
      if(byId("explorer-favorites-only").checked) params.set("favorites",[...favorites].join(",")||"0");
      const data=await apiGet("/api/games",{...Object.fromEntries(params),page,page_size:byId("explorer-page-size").value,sort_by:sortBy,sort_dir:sortDir});
      if(id!==requestId)return;
      rows=data.rows;
      page=data.page;
      const max=data.pages||1;
      meta.textContent=`${data.total.toLocaleString()} results · page ${page} of ${max}`;
      const totals=data.sales_summary;
      explainChart(document.querySelector(".explorer-pager"),"Catalog search",
        "Each row or card represents one platform release. Global sales include Japan and other territories as well as North America and Europe. These totals cover every matching page.",
        data.total?chartNumber(data.total)+" releases across "+chartNumber(totals.titles)+" titles sold "+chartNumber(totals.global)+"M copies worldwide. "+regions.map((name,i)=>name+" "+chartNumber(totals.regions[i])+"M").join(" · ")+". Regional figures may differ slightly from global sales because of rounding.":"No matches. Try a broader search.",
        "Explain these results");
      const input=byId("goto-page-input");
      input.max=max;
      input.value=page;
      const pager=byId("explorer-page-numbers");
      pager.replaceChildren();
      for(const [label,target] of [["Previous",page-1],["Next",page+1]]){
        const btn=document.createElement("button");
        btn.className="btn btn-ghost btn-sm";
        btn.textContent=label;
        btn.disabled=target<1||target>max;
        btn.onclick=()=>{page=target;loadGames();};
        pager.append(btn);
      }
      renderRows();
    }
    const refresh=()=>{page=1;loadGames();};
    form.onsubmit=e=>{e.preventDefault();refresh();};
    form.onchange=byId("explorer-page-size").onchange=refresh;
    byId("q").oninput=()=>{clearTimeout(timer);timer=setTimeout(refresh,220);};
    byId("explorer-reset").onclick=()=>{form.reset();refresh();};
    byId("explorer-surprise").onclick=async()=>{
      form.reset();
      byId("q").value=(await apiGet("/api/random-game",{},false)).Name;
      refresh();
    };
    byId("goto-page-btn").onclick=()=>{
      const input=byId("goto-page-input");
      page=Math.min(+input.max,Math.max(1,Math.floor(+input.value)));
      loadGames();
    };
    const modes=document.querySelectorAll("#explorer-view-toggle button");
    modes.forEach(btn=>btn.onclick=()=>{
      grid.hidden=btn.dataset.mode==="table";
      byId("explorer-table-wrap").hidden=!grid.hidden;
      modes.forEach(item=>item.classList.toggle("is-active",item===btn));
    });
    byId("clear-compare-btn").onclick=()=>{selected.clear();renderRows();};
    const modal=byId("compare-modal");
    byId("open-compare-btn").onclick=()=>{
      modal.hidden=false;
      showBattle([...selected.values()]);
      byId("compare-close").focus();
    };
    byId("compare-close").onclick=()=>modal.hidden=true;
    document.addEventListener("keydown",e=>{if(e.key==="Escape")modal.hidden=true;});
    document.querySelectorAll("#games-table th[data-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const key = th.dataset.sort;
        if (sortBy === key) sortDir = sortDir === "asc" ? "desc" : "asc";
        else {
          sortBy = key;
          sortDir = "desc";
        }
        loadGames();
      });
    });
    loadGames();
  }

}

function initPrediction() {
  // Prediction page
  const predictForm = document.getElementById("predict-form");
  if (predictForm) {
    const resultBox = document.getElementById("predict-result");
    const randomButton = document.getElementById("random-game");
    const resetButton = document.getElementById("reset-prediction");
    const initialResult = resultBox.innerHTML;
    const submit=predictForm.querySelector("button[type=submit]");
    let pending, debounce, baseline;
    function cancelPrediction(){
      clearTimeout(debounce);
      pending?.abort();
      pending=null;
      submit.disabled=false;
      resultBox.removeAttribute("aria-busy");
    }
    function restart(){
      cancelPrediction();
      baseline=null;
    }
    predictForm.addEventListener("reset",restart);
    predictForm.addEventListener("input",()=>{
      if(!baseline && !pending)return;
      cancelPrediction();
      window.dispatchEvent(new Event("prediction:reset"));
      if(!predictForm.checkValidity()){
        resultBox.innerHTML=initialResult;
        return;
      }
      resultBox.innerHTML='<div class="loading-state">Updating forecast…</div>';
      debounce=setTimeout(()=>predictForm.requestSubmit(),500);
    });
    randomButton?.addEventListener("click", async () => {
      restart();
      resultBox.innerHTML=initialResult;
      window.dispatchEvent(new Event("prediction:reset"));
      randomButton.disabled = true;
      try {
        const response = await fetch("/api/random-game");
        const values = await response.json();
        if (!response.ok) throw new Error(values.error || "Could not load a random game.");
        Object.entries(values).forEach(([name, value]) => {
          const field = predictForm.elements[name];
          if (!field) return;
          field.value = value;
          field.setCustomValidity("");
          field.closest(".field")?.classList.remove("field-invalid");
          field.classList.remove("shuffle");
          void field.offsetWidth;
          field.classList.add("shuffle");
        });
        resultBox.innerHTML = initialResult;

        window.dispatchEvent(new CustomEvent("prediction:reset"));
        showToast(values.Year ? "Random game loaded" : "Unknown year. Choose a scenario year.", "success");
      } catch (error) {
        showToast(error.message, "error");
      } finally {
        randomButton.disabled = false;
      }
    });

    resetButton?.addEventListener("click", () => {
      window.setTimeout(() => {
        predictForm.querySelectorAll(".field-invalid").forEach((field) => field.classList.remove("field-invalid"));
        predictForm.querySelectorAll("input, select").forEach((field) => field.setCustomValidity(""));
        resultBox.innerHTML = initialResult;

        window.dispatchEvent(new CustomEvent("prediction:reset"));
      }, 0);
    });

    predictForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      predictForm.querySelectorAll(".field-invalid").forEach((field) => field.classList.remove("field-invalid"));
      const invalidFields = [...predictForm.querySelectorAll("[required]")].filter((field) => !field.value.trim());
      if (invalidFields.length) {
        invalidFields.forEach((field) => field.closest(".field")?.classList.add("field-invalid"));
        invalidFields[0].reportValidity();
        return;
      }
      cancelPrediction();
      const request=pending=new AbortController();
      resultBox.setAttribute("aria-busy","true");
      const fd = new FormData(predictForm);
      const payload = {
        Name: fd.get("Name"),
        Platform: fd.get("Platform"),
        Year: fd.get("Year"),
        Genre: fd.get("Genre"),
        Publisher: fd.get("Publisher"),
        model: fd.get("model"),
      };
      window.dispatchEvent(new Event("prediction:reset"));
      resultBox.innerHTML = `<div class="loading-state">Running model… <div class="skeleton" style="height:28px;margin-top:12px"></div></div>`;
      const btn = predictForm.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        const res = await fetch("/api/predict", {
          signal:request.signal,
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if(request!==pending)return;
        if (!res.ok) throw new Error(data.error || "Prediction failed");

        const hist = data.history || {};
        const top = (hist.top || [])
          .map(
            (g) =>
              `<li><strong>${escapeHTML(g.Name)}</strong> (${g.Year ?? "—"}) — ${formatSales(g.Global_Sales)}</li>`
          )
          .join("");
        const interval = data.prediction_interval;
        const intervalMarkup = interval
          ? `<div class="hint" style="margin-top:0.65rem">Approx. ${(interval.level * 100).toFixed(0)}% historical range: <strong>${formatSales(interval.lower, 2)} – ${formatSales(interval.upper, 2)}</strong></div>`
          : "";
        const compareRows = (data.comparisons || []).map((item) =>
          `<tr><td>${escapeHTML(item.model)}</td><td class="num">${formatSales(item.prediction)}</td></tr>`
        ).join("");
        const comparisonMarkup = compareRows
          ? `<div class="table-wrap model-prediction-table"><table class="data"><thead><tr><th>Model</th><th>Estimate</th></tr></thead><tbody>${compareRows}</tbody></table></div>`
          : "";
        const percentile = Number(data.percentile || 0);

        resultBox.innerHTML = `
          <div class="big" data-prediction-value="${Number(data.prediction)}">${formatSales(data.prediction,3)}</div>
          <div class="unit">Predicted global sales</div>
          <div class="percentile-row"><span>Dataset percentile</span><strong>${formatOrdinalPercentile(percentile)}</strong></div>
          <div class="percentile-gauge" role="meter" aria-label="Dataset percentile" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${percentile}"><span style="width:${Math.max(0, Math.min(100, percentile))}%"></span></div>
          ${intervalMarkup}
          <div class="pill-row" style="margin-top:0.8rem">
            <span class="pill">${escapeHTML(data.inputs.Name)}</span>
            <span class="pill">${escapeHTML(data.inputs.Platform)}</span>
            <span class="pill">${escapeHTML(data.inputs.Year)}</span>
            <span class="pill">${escapeHTML(data.inputs.Genre)}</span>
            <span class="pill">${escapeHTML(data.inputs.Publisher)}</span>
            <span class="pill">Model: ${escapeHTML(data.model || "—")}</span>
          </div>
          ${comparisonMarkup}
          <div style="margin-top:1rem;color:var(--muted);font-size:0.88rem">
            ${
              hist.count
                ? `Comparable titles in dataset: <strong style="color:var(--text)">${hist.count}</strong>
                   · Median sales ${formatSales(hist.median)}`
                : "No close historical matches found for this combination."
            }
          </div>
          ${top ? `<ul style="margin:0.7rem 0 0;padding-left:1.1rem;color:var(--muted);font-size:0.85rem">${top}</ul>` : ""}
        `;
        const cover=decorateCover(resultBox,payload);
        const comparison=document.createElement("div");
        comparison.className="forecast-change";
        comparison.setAttribute("role","status");
        if(!baseline || baseline.inputs.Name!==payload.Name){
          baseline={inputs:payload,score:data.prediction};
        }
        const diff=Math.round((data.prediction-baseline.score)*1000)*1000;
        const changes=Object.keys(payload).filter(k=>payload[k]!==baseline.inputs[k]);
        const note=document.createElement("span");
        note.textContent=changes.length?
          diff.toLocaleString("en-US",{signDisplay:"exceptZero"})+" copies vs original "+formatSales(baseline.score,3)+" · Changed "+changes.join(", "):
          "Live comparison on · Change a release detail to see the difference.";
        comparison.append(note);
        if(changes.length){
          const restore=document.createElement("button");
          restore.type="button";
          restore.className="btn btn-sm btn-ghost";
          restore.textContent="Restore original";
          restore.onclick=()=>{
            Object.entries(baseline.inputs).forEach(([key,value])=>predictForm.elements[key].value=value);
            predictForm.requestSubmit();
          };
          comparison.append(restore);
        }
        cover.after(comparison);
        data.request=payload;
        window.dispatchEvent(new CustomEvent("prediction:complete", { detail: data }));
      } catch (err) {
        if(request!==pending)return;
        resultBox.innerHTML = `<div class="error-state">${escapeHTML(err.message)}</div>`;
        showToast(err.message, "error");
      } finally {
        if(request===pending){
          pending=null;
          btn.disabled=false;
          resultBox.removeAttribute("aria-busy");
        }
      }
    });
  }

}

function initDatasetInfo() {
  const profile = window.DATASET_PROFILE;
  if (!profile) return;
  const {distributions:d} = profile;
  const dimension = document.getElementById("profile-dimension");
  function showCounts(){
    const key=dimension.value;
    const {labels,values}=d[key];
    const colors={year:"#3dd6c6",platform:"#56aaff",genre:"#a78bfa"};
    document.getElementById("profile-count").textContent=
      values.reduce((a,b)=>a+b,0).toLocaleString()+" releases"+(key==="year"?" with a known year":"");
    explainChart("profile-bars","Release counts by "+key,
      "Each bar counts platform releases by "+key+". A game released on several platforms counts once per platform."+(key==="year"?" "+chartNumber(profile.missing.Year||0)+" releases lack a year and are excluded here.":" Undated releases are included."),
      "Highest count: "+peakLabel(labels,values," releases"));
    SalesCharts.datasetBar("profile-bars",labels,values,"Releases",colors[key]);
  }
  explainChart(document.querySelector(".quality-card > div:last-child"),"Data completeness",
    "The ring shows the percentage of filled cells across all "+chartNumber(profile.rows)+" releases and "+profile.columns+" columns. It measures completeness, not accuracy.",
    chartNumber(profile.total_missing)+" empty cells out of "+chartNumber(profile.rows*profile.columns)+".","Explain this score");
  dimension.onchange=showCounts;
  showCounts();

  document.getElementById("dataset-dict-search").oninput = e => {
    const query = e.target.value.trim().toLowerCase();
    document.querySelectorAll("#dataset-dict-table tbody tr").forEach(row=>{
      row.hidden = !row.textContent.toLowerCase().includes(query);
    });
  };
}

function initThemeToggle() {
  const toggle = document.getElementById("theme-toggle");
  if (!toggle) return;
  const icon = toggle.querySelector("i");
  const savedTheme = localStorage.getItem("vgsales-theme");
  const prefersLight = window.matchMedia("(prefers-color-scheme: light)").matches;

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    const isLight = theme === "light";
    toggle.setAttribute("aria-label", `Switch to ${isLight ? "cyberpunk" : theme==="dark"?"light":"dark"} theme`);
    toggle.title = `Switch to ${isLight ? "cyberpunk" : theme==="dark"?"light":"dark"} theme`;
    if (icon) icon.className = `fa-solid ${isLight ? "fa-sun" : "fa-moon"}`;
  }

  applyTheme(savedTheme || (prefersLight ? "light" : "dark"));
  toggle.addEventListener("click", () => {
    const nextTheme = {dark:"light",light:"cyber",cyber:"dark"}[document.documentElement.dataset.theme];
    localStorage.setItem("vgsales-theme", nextTheme);
    applyTheme(nextTheme);
    document.querySelectorAll(".js-plotly-plot").forEach(chart=>Plotly.relayout(chart,{
      "font.color":getComputedStyle(document.documentElement).getPropertyValue("--muted").trim()
    }));
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initDock();
  initCommandPalette();
  initThemeToggle();
  initAnalytics();
  initExplorer();
  initPrediction();

  initDatasetInfo();
  initKonamiEasterEgg();
  if(!matchMedia("(prefers-reduced-motion: reduce)").matches) initParticles();
});
