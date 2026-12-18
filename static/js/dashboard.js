(() => {
  const $ = id => document.getElementById(id);
  const safe = escapeHTML;
  const n = value => value.toLocaleString("en-US",{maximumFractionDigits:2});
  const sales = rows => rows.reduce((sum,g)=>sum+g.sales,0);
  const groups = (rows,key) => {
    const map=new Map();
    for(const g of rows){
      if(!map.has(g[key]))map.set(g[key],[]);
      map.get(g[key]).push(g);
    }
    return [...map].sort((a,b)=>sales(b[1])-sales(a[1]));
  };
  const options = values => values.map(v=>`<option>${safe(v)}</option>`).join("");
  const colors=["#45edbe","#9970ff","#ff7999","#ffcd62"];
  function plot(target,traces,layout={}){
    Plotly.newPlot(target,traces,{
      paper_bgcolor:"transparent",plot_bgcolor:"transparent",font:{color:themeInk(),family:"Space Grotesk"},
      margin:{t:30,b:50,l:54,r:20},legend:{orientation:"h"},...layout
    },{displayModeBar:false,responsive:true});
  }
  const field=$("market-panel");
  let games=[],titles=[],publishers=[],platforms=[],genres=[];
  const catalog=async()=>{
    const response=await fetch("/api/catalog");
    if(!response.ok)throw Error("Catalog unavailable");
    const rows=await response.json();
    return rows.map(([rank,name,platform,year,genre,publisher,na,eu,jp,other,sales])=>
      ({rank,name,platform,year,genre,publisher,na,eu,jp,other,sales}));
  };

  function rivals(){
    field.innerHTML=`<span class="arc-label">RIVALRIES</span><h2>Compare release histories</h2>
      <div class="arc-tools"><select id="dimension" aria-label="Compare by"><option value="publisher">Publishers</option><option value="platform">Platform lifecycle</option><option value="name">Franchise keywords</option></select>
      <input id="left" aria-label="First rival" list="rival-list"><input id="right" aria-label="Second rival" list="rival-list"><datalist id="rival-list"></datalist>
      <button class="btn btn-primary" id="battle">Compare</button></div><div id="versus" class="grid grid-2"></div><div id="trends"></div>
`;
    function compare(){
      const key=$("dimension").value;
      $("versus").innerHTML="";
      const traces=["left","right"].map((id,i)=>{
        const term=$(id).value.trim().toLowerCase();
        const matches=games.filter(g=>term&&(key==="name"?g.name.toLowerCase().includes(term):g[key].toLowerCase()===term));
        const byYear=groups(matches.filter(g=>g.year),"year");
        const peak=byYear[0]?.[0]||"—";
        const totals=new Map(byYear.map(([year,set])=>[year,sales(set)]));
        const x=Array.from({length:41},(_,i)=>1980+i);
        $("versus").insertAdjacentHTML("beforeend",`<div class="signal"><h3>${safe($(id).value)}</h3><b>${n(sales(matches))}M</b><p>${n(matches.length)} releases · Peak ${peak} · ${matches.filter(g=>!g.year).length} undated</p></div>`);
        return {x,y:x.map(year=>totals.get(year)||0),name:safe($(id).value),mode:"lines+markers",line:{color:colors[i],width:3},hovertemplate:"%{x} · %{y:.2f}M<extra></extra>"};
      });
      const peaks=traces.map((t,i)=>($(i?"right":"left").value||"No selection")+": "+(t.y.some(Boolean)?peakLabel(t.x,t.y):"no matching dated releases."));
      explainChart("trends","Rivalries",
        "Each line tracks lifetime sales by release year across the full catalog. The higher point sold more for that year’s releases. Undated games count toward totals only. Keyword matches can overlap and coverage after 2016 is limited.",
        "Peak years — "+peaks.join(" "));
      plot("trends",traces,{height:355,yaxis:{title:"M copies",rangemode:"tozero"}});
    }
    $("dimension").onchange=()=>{
      const key=$("dimension").value;
      const values=key==="name"?["Mario","Pokémon","Pokemon","FIFA","Call of Duty","Grand Theft Auto",...titles]:key==="publisher"?publishers:platforms;
      $("rival-list").innerHTML=options(values);
      $("left").value=key==="name"?"Mario":"";
      $("right").value=key==="name"?"FIFA":"";
      if(key!=="name")[$("left").value,$("right").value]=groups(games,key).slice(0,2).map(a=>a[0]);
      compare();
    };
    $("battle").onclick=compare;
    $("dimension").onchange();
  }

  function markets(){
    const sets=genres.map(label=>({label,rows:games.filter(g=>g.genre===label)}));
    const leaders=["na","eu","jp","other"].map((key,i)=>{
      const total=rows=>rows.reduce((sum,g)=>sum+g[key],0);
      const best=sets.map(g=>({label:g.label,value:total(g.rows)})).sort((a,b)=>b.value-a.value)[0];
      return `<div class="signal"><span class="arc-label">${regions[i]}</span><b>${safe(best.label)}</b><p>${n(best.value)}M copies · ${n(100*best.value/total(games))}% of regional sales</p></div>`;
    });
    field.innerHTML='<h2>Best-selling genre in each region</h2><div class="grid grid-2">'+leaders.join("")+'</div>';
    explainChart(field.querySelector(".grid"),"Regional leaders",
      "The cards show the best-selling genre in each market. The percentage divides that genre’s sales by all sales in the same region.",
      "These rankings use all "+n(games.length)+" releases across the full catalog, independent of the filters above.","Explain these results");
  }

  async function hub(){
    games=await catalog();
    const list=key=>[...new Set(games.map(g=>g[key]))].sort();
    titles=list("name");publishers=list("publisher");platforms=list("platform");genres=list("genre");
    $("arc-count").textContent=n(games.length)+" releases · "+n(titles.length)+" titles · "+platforms.length+" platforms · "+games.filter(g=>!g.year).length+" undated";
    const modes={rivals,markets};
    const buttons=[...$("modes").children];
    buttons.forEach(btn=>btn.onclick=()=>{
      buttons.forEach(b=>b.setAttribute("aria-pressed",b===btn));
      history.replaceState(null,"","#"+btn.dataset.mode);
      modes[btn.dataset.mode]();
    });
    const linked=buttons.find(b=>b.dataset.mode===location.hash.slice(1));
    const first=linked||buttons[0];
    first.setAttribute("aria-pressed","true");
    modes[first.dataset.mode]();
    if(linked)$("market-analysis").scrollIntoView();
  }

  function predictionDetails(){
    const form=$("predict-form");
    window.addEventListener("prediction:complete",({detail:d})=>{
      window.dispatchEvent(new Event("resize"));
      const ref=d.reference;
      const act=d.actual_in_dataset;
      $("prediction-contributions-summary").textContent=ref?"Compared with "+Object.values(ref.inputs).join(" / ")+" ("+formatSales(ref.prediction,3)+"). Plus increases the estimate and minus lowers it.":"";
      const result=document.createElement("div");
      result.className="signal";
      const feature=d.inputs;
      const warnings=[];
      if(feature.Year>2016)warnings.push("Limited coverage after 2016");
      if(feature.PublisherGroup==="Other")warnings.push("Publisher modeled in the Other group");
      if(!d.context||d.context.sample<20)warnings.push("Few similar releases");
      const actual=act?`<p>Recorded on ${safe(act.Platform)} · <b>${act.Global_Sales}M</b> · Absolute difference ${Math.abs(act.Global_Sales-d.prediction).toFixed(3)}M. This release was included in the production fit.</p>`:"";
      result.innerHTML=`<span class="arc-label">EVIDENCE CHECK</span><p>${warnings.join(" · ")||"Within the main historical period. Blockbuster outcomes remain difficult to forecast."}</p>${actual}
        <button class="btn btn-ghost" id="report">Download forecast</button> <button class="btn btn-ghost" id="print-forecast">Save PDF</button>`;
      $("predict-result").append(result);
      $("report").onclick=()=>{
        const link=document.createElement("a");
        link.download="Game Pulse - forecast.json";
        link.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:"application/json"}));
        link.click();
        setTimeout(()=>URL.revokeObjectURL(link.href),1000);
      };
      $("print-forecast").onclick=()=>window.print();
    });
    const rank=new URLSearchParams(location.search).get("rank");
    if(rank)apiGet("/api/game-detail",{rank}).then(g=>{
      for(const key of ["Name","Platform","Genre","Year","Publisher"])$(key).value=g[key]??"";
      if(g.Year)form.requestSubmit();else showToast("Release year unavailable. Enter a scenario year.");
    }).catch(()=>showToast("Release not found"));
  }

  function guide(){
    const steps=[
      ["/","The question","Can title and release details predict global copies sold? The overview summarizes all platform releases."],
      ["/dataset","Source data","Check missing values and distributions. Regional totals and rank would reveal the target, so they stay outside the model."],
      ["/analytics","Market patterns","Select a platform and genre to find its top publishers."],
      ["/performance","Model selection","Compare average errors on games the models had never seen."],
      ["/predict?compare=1","Live forecast","Choose Random data and predict. Compare estimates, the historical range and the effect of each input."],
      ["/studio","Market Studio","Explore the regional sales globe and compare platform trends by release year."]
    ];
    const index=Number(new URLSearchParams(location.search).get("tour"));
    function visit(i){const url=new URL(steps[i][0],location.origin);url.searchParams.set("tour",i);location.assign(url);}
    const start=document.createElement("button");
    start.className="btn btn-primary";
    start.textContent="Guided demo";
    start.onclick=()=>visit(0);
    document.querySelector(".tools-panel").append(start);
    if(!location.search.includes("tour=")||!steps[index])return;
    const panel=document.createElement("aside");
    panel.className="card guide";
    panel.innerHTML=`<span class="arc-label">DEMO ${index+1}/6</span><h3>${steps[index][1]}</h3><p>${steps[index][2]}</p><button class="btn btn-ghost">Exit</button><button class="btn btn-primary">${index===5?"Finish":"Next →"}</button>`;
    const exit=()=>{panel.remove();history.replaceState(null,"",location.pathname);};
    panel.querySelector("button").onclick=exit;
    panel.lastChild.onclick=()=>index===5?exit():visit(index+1);
    document.body.append(panel);
  }

  function insights(){
    const d=window.OVERVIEW_CHARTS;
    const row=document.createElement("section");
    row.className="signal-row";
    document.querySelectorAll("[data-spark]").forEach(card=>{
      const values=d.sparklines[card.dataset.spark];
      const metric=card.dataset.spark;
      const definition={games:"the number of platform releases",sales:"combined lifetime sales",avg:"average lifetime sales per platform release"};
      explainChart(card.querySelector(".kpi-foot"),definition[metric],
        "The line tracks "+definition[metric]+" by release year from "+d.spark_years[0]+" through "+d.spark_years.at(-1)+". The large number covers the entire catalog, including undated releases.",
        "Peak: "+peakLabel(d.spark_years,values,metric==="games"?" releases":"M copies"),"Explain trend");
      const low=Math.min(...values),range=Math.max(...values)-low||1;
      const points=values.map((v,i)=>[i*79/(values.length-1),20-18*(v-low)/range].join(",")).join(" ");
      card.querySelector("svg").innerHTML=`<title>Release-year trend, 2005–2016</title><polyline points="${points}" fill="none" stroke="currentColor" stroke-width="1.6"/>`;
    });
    const best=d.top_games;
    const topSales=best.reduce((t,g)=>t+g.Global_Sales,0);
    const allSales=d.genre.values.reduce((a,b)=>a+b,0);
    explainChart(document.querySelector(".best-list details:last-of-type"),"Top ten releases",
      "Each bar represents one game on one platform. The longest is the worldwide bestseller and other bars show sales relative to it. Open a row for its regional breakdown.",
      "The top ten sold "+n(topSales)+"M copies combined, about "+n(100*topSales/allSales)+"% of catalog sales.");
    const peak=Math.max(...d.yearly.sales);
    const year=d.yearly.years[d.yearly.sales.indexOf(peak)];
    const total=allSales;
    const widgets=[
      ["fa-trophy","Release peak",year,n(peak)+"M copies · dated games","/studio"],
      ["fa-crosshairs","Leading genre",d.genre.labels[0],(d.genre.values[0]*100/total).toFixed(1)+"% of global sales","/analytics#markets"],
      ["fa-gamepad","Platform leader",d.platform.labels[0],n(d.platform.values[0])+"M copies across all years","/analytics#rivals"]
    ];
    row.innerHTML=widgets.map(([icon,title,value,sub,url])=>`<a class="signal" href="${url}"><span class="arc-label"><i class="fa-solid ${icon}"></i> ${title}</span><b>${safe(value)}</b><small>${sub} ↗</small></a>`).join("");
    document.querySelector(".kpi-row-6").after(row);
  }

  function covers(){
    const button=document.createElement("button");
    button.className="btn btn-sm btn-ghost";
    button.textContent="Load cover art";
    const cache=new Map();
    function applyArt(card,art){
      const img=new Image();
      img.alt=art.title;
      img.onload=()=>{
        card.querySelector(".cover").replaceChildren(img);
        if(card.querySelector(".art-source"))return;
        const source=document.createElement("a");
        source.href="https://en.wikipedia.org/?curid="+art.pageid;
        source.textContent="Artwork · Wikipedia ↗";
        source.className="hint art-source";
        source.target="_blank";
        source.rel="noopener";
        card.append(source);
      };
      img.src=art.thumbnail.source;
    }
    $("explorer-grid").addEventListener("covers:rendered",()=>{
      for(const card of $("explorer-grid").children){
        const art=cache.get(card.querySelector("h3").textContent);
        if(art)applyArt(card,art);
      }
    });
    button.title="Look up the visible game titles on English Wikipedia";
    document.querySelector(".explorer-toolbar-controls").append(button);
    button.onclick=async()=>{
      document.querySelector('[data-mode="grid"]').click();
      const cards=[...$("explorer-grid").children];
      button.disabled=true;
      button.textContent="Finding covers…";
      let found=0;
      try{
        for(let i=0;i<cards.length;i+=15){
          const chunk=cards.slice(i,i+15);
          const titles=chunk.map(c=>c.querySelector("h3").textContent);
          const params=new URLSearchParams({action:"query",format:"json",formatversion:"2",origin:"*",prop:"pageimages|description",piprop:"thumbnail",pithumbsize:"320",pilicense:"any",pilimit:"45",titles:titles.flatMap(t=>[t,t+" (video game)"]).join("|")});
          const r=await fetch("https://en.wikipedia.org/w/api.php?"+params,{signal:AbortSignal.timeout(9000)});
          const pages=(await r.json()).query.pages;
          chunk.forEach((card,j)=>{
            const p=pages.find(p=>p.thumbnail&&/video game/i.test(p.description||"")&&p.title.replace(/ \(video game\)$/,"").toLowerCase()===titles[j].toLowerCase());
            if(!p||!p.thumbnail.source.startsWith("https://upload.wikimedia.org/"))return;
            cache.set(titles[j],p);
            applyArt(card,p);
            found++;
          });
        }
        showToast(found+" artwork matches. Other titles keep genre artwork.");
      }catch{showToast("Online artwork unavailable. Genre artwork retained.");}
      finally{button.disabled=false;button.textContent="Load cover art";}
    };
  }

  document.addEventListener("DOMContentLoaded",()=>{
    if(!sessionStorage.getItem("pulseIntro")&&!motionOff.matches){
      const boot=document.createElement("div");
      boot.className="boot";
      boot.textContent="Game Pulse";
      boot.setAttribute("aria-hidden","true");
      document.body.append(boot);
      sessionStorage.setItem("pulseIntro","1");
      setTimeout(()=>boot.remove(),1000);
    }
    guide();
    if(field)hub().catch(()=>field.textContent="Unable to load the catalog. Reload to try again.");
    if($("predict-form"))predictionDetails();
    if($("explorer-grid"))covers();
    if(window.OVERVIEW_CHARTS)insights();

    if(!matchMedia("(prefers-reduced-motion: reduce)").matches){
      document.addEventListener("pointermove",e=>{
        const target=e.target.closest(".overview-hero,.signal");
        if(!target)return;
        const rect=target.getBoundingClientRect();
        target.style.setProperty("--x",e.clientX-rect.left+"px");
        target.style.setProperty("--y",e.clientY-rect.top+"px");
      });
    }
  });
})();

