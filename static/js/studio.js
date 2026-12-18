(async function marketStudio(){
  const $=id=>document.getElementById(id);
  const fmt=v=>v.toLocaleString("en-US",{maximumFractionDigits:2});
  const sum=(rows,key)=>rows.reduce((a,r)=>a+r[key],0);
  const names=["North America","Europe","Japan","Rest of world","Global"];
  const palette=["#43edc1","#5aaaff","#c097ff","#ffbb64"];
  const coordinates=[[-99,42],[12,50],[138,36]];
  const filters=[["platform-filter",2],["genre-filter",4],["publisher-filter",5]];
  const globe=$("planet");
  let catalog;
  try{
    const response=await fetch("/api/catalog");
    if(!response.ok)throw Error();
    catalog=await response.json();
  }catch{
    $("volume").textContent="Catalog unavailable";
    $("coverage").textContent="Refresh the page to retry.";
    return;
  }
  let market=4,year="all",key=1,page=0,timer,filtered,rows,ranking=[],ready=false,failed=false;
  const years=[...new Set(catalog.map(r=>r[3]).filter(Boolean))].sort((a,b)=>a-b);
  const yearsRange=Array.from({length:years.at(-1)-years[0]+1},(_,i)=>years[0]+i);
  const size=8;
  const scope=()=>year==="all"?"All years":year===null?"Undated":String(year);
  const measure=()=>6+market;
  const describe=(label,set)=>label+" · "+fmt(set.length)+" releases · "+fmt(sum(set,measure()))+"M copies";
  const press=(btn,on)=>btn.setAttribute("aria-pressed",String(on));
  function selectRegion(index){
    market=index;
    draw();
    if(ready){
      const [lon,lat]=coordinates[index]||[-43,32];
      Plotly.relayout(globe,{"geo.projection.rotation.lon":lon,"geo.projection.rotation.lat":lat});
    }
  }
  for(let i=0;i<4;i++){
    const b=document.createElement("button");
    b.className="market-choice";
    b.style.setProperty("--tone",palette[i]);
    b.innerHTML=`<i></i><span>${names[i]}</span><b></b><small></small>`;
    b.onclick=()=>selectRegion(market===i?4:i);
    $("regions").append(b);
    const piece=document.createElement("i");
    piece.style.background=palette[i];
    $("region-strip").append(piece);
  }
  $("global").onclick=()=>selectRegion(4);
  function updateMap(values){
    const max=Math.max(...values,.01);
    const text=values.slice(0,3).map((v,i)=>names[i]+" · "+fmt(v)+"M copies");
    const sizes=values.slice(0,3).map(v=>v?10+29*Math.sqrt(v/max):0);
    const opacity=coordinates.map((_,i)=>market===i||market===4?1:.48);
    $("globe-hint").textContent=market===3?"Rest of world combines territories without a single map location.":"Drag to rotate · Select a marker";
    if(failed){
      globe.textContent="Regional totals are available in the market list.";
      return;
    }
    if(ready){
      Plotly.restyle(globe,{"marker.size":[sizes],"marker.opacity":[opacity],text:[text]},[0]);
      return;
    }
    if(globe.dataset.pending)return;
    globe.dataset.pending="true";
    const fallback=()=>{failed=true;globe.textContent="Globe unavailable. Use the market list to explore sales.";};
    if(!window.Plotly)return fallback();
    Plotly.newPlot(globe,[{type:"scattergeo",mode:"markers",lon:coordinates.map(p=>p[0]),lat:coordinates.map(p=>p[1]),
      text,hoverinfo:"text",marker:{size:sizes,opacity,color:palette.slice(0,3),line:{width:2,color:"#e8ffff"}}}],
      {paper_bgcolor:"transparent",margin:{l:5,r:5,t:5,b:5},geo:{
        projection:{type:"orthographic",rotation:{lon:-43,lat:32}},bgcolor:"transparent",
        showland:true,landcolor:"#195575",showocean:true,oceancolor:"#0a203d",
        showcountries:true,countrycolor:"#30758d",coastlinecolor:"#63dfde",framecolor:"#6bf2e8",framewidth:2,
        lataxis:{showgrid:true,gridcolor:"#214163"},lonaxis:{showgrid:true,gridcolor:"#214163"}
      }},{topojsonURL:"/static/",responsive:true,displayModeBar:false}).then(()=>{
        ready=true;
        globe.on("plotly_click",event=>selectRegion(event.points[0].pointNumber));
        selectRegion(market);
      }).catch(fallback);
  }
  function stop(){
    clearInterval(timer);timer=null;
    $("play-years").textContent="▶ Play";
    replay.textContent="▶ Play rankings";
  }
  function manual(value){stop();year=value;draw();}
  $("all-years").onclick=()=>manual("all");
  $("unknown").onclick=()=>manual(null);
  $("play-years").onclick=()=>{
    if(timer)return stop();
    const populated=years.filter(y=>filtered.some(r=>r[3]===y));
    if(!populated.length)return;
    let i=populated.indexOf(year);
    if(i<0||i===populated.length-1)i=-1;
    $("play-years").textContent="Ⅱ Pause";
    replay.textContent="Ⅱ Pause rankings";
    function advance(){
      year=populated[++i];draw();
      if(i===populated.length-1)stop();
    }
    timer=setInterval(advance,+$("speed").value);
    advance();
  };
  $("speed").onchange=()=>{if(timer){stop();$("play-years").click();}};
  for(const y of yearsRange){
    const bar=document.createElement("button");
    bar.innerHTML="<i></i>";
    bar.onclick=()=>manual(y);
    bar.onmouseenter=bar.onfocus=()=>$("year-info").textContent=bar.title;
    bar.onmouseleave=bar.onblur=()=>$("year-info").textContent=describe(scope(),rows);
    $("year-bars").append(bar);
    if((y-yearsRange[0])%10===0){
      const label=document.createElement("span");
      label.textContent=y;$("year-axis").append(label);
    }
  }
  function renderTimeline(){
    const cohorts=new Map(yearsRange.map(y=>[y,[]]));
    for(const r of filtered)if(r[3]!=null)cohorts.get(r[3]).push(r);
    const values=yearsRange.map(y=>sum(cohorts.get(y),measure()));
    const max=Math.max(.01,...values);
    [...$("year-bars").children].forEach((b,i)=>{
      const y=yearsRange[i];
      b.title=describe(y,cohorts.get(y));
      b.setAttribute("aria-label",b.title);
      b.firstChild.style.height=100*values[i]/max+"%";
      b.firstChild.style.opacity=cohorts.get(y).length?1:.25;
      press(b,y===year);
    });
    $("year-info").textContent=describe(scope(),rows);
    const undated=filtered.filter(r=>r[3]==null).length;
    explainChart($("year-info").parentElement,"Market timeline",
      "Each bar totals lifetime "+names[market]+" sales for releases from that year across the current platform, genre and publisher filters. Select a year to focus the globe and rankings.",
      (values.some(Boolean)?"Peak: "+peakLabel(yearsRange,values):"No dated sales here.")+" "+fmt(undated)+" undated releases are available separately.");
    $("unknown").textContent="Undated ("+filtered.filter(r=>r[3]==null).length+")";
    replay.disabled=$("play-years").disabled=!filtered.some(r=>r[3]!=null);
    press($("unknown"),year===null);press($("all-years"),year==="all");
  }
  function drill(item){
    stop();
    const detail=$("breakdown");
    detail.hidden=false;
    const header=document.createElement("strong");
    header.textContent=describe(item.label,item.rows)+" · Select a release to forecast";
    detail.replaceChildren(header);
    for(const r of [...item.rows].sort((a,b)=>b[measure()]-a[measure()])){
      const a=document.createElement("a");
      a.href="/predict?rank="+r[0];
      a.textContent=r[1]+" · "+r[2]+" · "+(r[3]??"Undated")+" · "+fmt(r[measure()])+"M ↗";
      detail.append(a);
    }
    detail.scrollTop=0;
    detail.scrollIntoView({block:"nearest"});
  }
  let priorRanks=new Map(), priorKey="", previousYear;
  const replay=document.createElement("button");
  replay.textContent="▶ Play rankings";
  replay.type="button";
  replay.onclick=()=>{
    $("play-years").click();
  };
  $("save-board").before(replay);
  function renderPage(){
    const search=$("find-leader").value.toLowerCase().trim();
    const matches=ranking.filter(item=>item.label.toLowerCase().includes(search));
    const pages=Math.ceil(matches.length/size);
    $("back-page").disabled=page===0;
    $("next-page").disabled=page+1>=pages;
    $("rank-page").textContent=pages?`${page+1} / ${pages} · ${fmt(matches.length)} results`:"No matching results";
    explainChart($("rank-page").parentElement,"Market rankings",
      "Bars compare "+({1:"titles across platforms",2:"platforms",4:"genres",5:"publishers"})[key]+" by "+names[market]+" sales. The longest possible bar represents the overall leader for these filters. Searching keeps the original ranks and scale.",
      matches.length?fmt(matches.length)+" results for "+scope()+". Highest match: "+matches[0].label+" with "+fmt(matches[0].total)+"M copies across "+fmt(matches[0].rows.length)+" releases.":"No matching results.");
    const board=$("leaders");
    const before=new Map([...board.children].map(row=>[row.dataset.label,
      {top:row.getBoundingClientRect().top,width:row.querySelector("i").style.width}]));
    board.replaceChildren();
    $("breakdown").hidden=true;
    for(const item of matches.slice(page*size,(page+1)*size)){
      const b=document.createElement("button");
      b.className="rank";
      b.innerHTML="<small></small><b></b><i></i><span></span>";
      b.children[0].textContent="#"+item.rank;
      b.children[1].textContent=item.label;
      b.children[2].style.width=(100*item.total/Math.max(.01,ranking[0].total))+"%";
      b.lastChild.textContent=fmt(item.total)+"M";
      b.onclick=()=>drill(item);
      b.dataset.label=item.label;
      const previous=priorRanks.get(item.label);
      if(previous && previous!==item.rank){
        const delta=previous-item.rank;
        const movement=document.createElement("em");
        movement.className=delta>0?"rank-up":"rank-down";
        movement.textContent=(delta>0?"▲":"▼")+Math.abs(delta);
        movement.title="Rank change since the previous year shown";
        b.children[1].append(movement);
      }
      board.append(b);
    }
    if(!motionOff.matches)for(const row of board.children){
      const old=before.get(row.dataset.label);
      const bar=row.querySelector("i");
      const distance=old?old.top-row.getBoundingClientRect().top:16;
      const opts={duration:Math.min(560,+$("speed").value*.8),easing:"cubic-bezier(.18,.78,.23,1)"};
      row.animate([{transform:"translateY("+distance+"px)",opacity:old ? .85 : 0},{transform:"translateY(0)",opacity:1}],opts);
      bar.animate([{width:old?.width||"0%"},{width:bar.style.width}],opts);
    }
  }
  function rank(){
    page=0;
    const context=JSON.stringify([market,key,...filters.map(([id])=>$(id).value)]);
    priorRanks=timer && context===priorKey && typeof year==="number" && typeof previousYear==="number" && previousYear<year
      ?new Map(ranking.map(item=>[item.label,item.rank])):new Map();
    previousYear=year;
    priorKey=context;
    const map=new Map();
    for(const row of rows){
      const label=row[key];
      if(!map.has(label))map.set(label,{label,total:0,rows:[]});
      const item=map.get(label);
      item.total+=Math.round(row[measure()]*100);
      item.rows.push(row);
    }
    ranking=[...map.values()].sort((a,b)=>b.total-a.total);
    ranking.forEach((v,i)=>{v.rank=i+1;v.total/=100;});
    $("rank-note").textContent=names[market]+" · "+scope()+" · "+(key===1?"Titles combine platform releases. ":"")+"Select a row to inspect releases.";
    if(priorRanks.size)$("rank-note").textContent+=" Arrows show changes from the previous year shown.";
    if(ranking.length>1 && ranking[0].total>0){
      const lead=ranking[0].total-ranking[1].total;
      $("rank-note").textContent+=" "+ranking[0].label+(lead>0?" leads "+ranking[1].label+" by "+fmt(lead)+"M copies.":" ties "+ranking[1].label+" for first.");
    }
    renderPage();
  }
  for(const btn of $("group-tabs").children){
    press(btn,+btn.dataset.key===key);
    btn.onclick=()=>{
      key=+btn.dataset.key;
      for(const b of $("group-tabs").children)press(b,b===btn);
      $("find-leader").value="";rank();
    };
  }
  $("find-leader").oninput=()=>{stop();page=0;renderPage();};
  $("back-page").onclick=()=>{stop();page--;renderPage();};
  $("next-page").onclick=()=>{stop();page++;renderPage();};
  $("save-board").onclick=()=>{
    const lines=[["Rank","Group","Market","Period","Platform","Genre","Publisher","Releases","Sales (M copies)"]];
    for(const item of ranking)lines.push([item.rank,item.label,names[market],scope(),...filters.map(([id])=>$(id).value||"All"),item.rows.length,item.total]);
    const csv=lines.map(line=>line.map(v=>'"'+(/^[=+@-]/.test(String(v))?"'":"")+String(v).replaceAll('"','""')+'"').join(",")).join("\r\n");
    const a=document.createElement("a");
    a.download="Game Pulse - Market rankings.csv";
    a.href=URL.createObjectURL(new Blob(["\ufeff",csv],{type:"text/csv;charset=utf-8"}));a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  function draw(){
    rows=year==="all"?filtered:filtered.filter(r=>r[3]===year);
    const regional=palette.map((_,i)=>sum(rows,6+i));
    const total=regional.reduce((a,b)=>a+b,0);
    $("scope").textContent=names[market]+" sales";
    $("period").textContent=scope();
    $("volume").innerHTML=fmt(sum(rows,measure()))+"M <small>copies</small>";
    $("coverage").textContent=rows.length?fmt(rows.length)+" releases · "+fmt(new Set(rows.map(r=>r[1])).size)+" titles":"No releases here. Change the year or reset filters.";
    [...$("regions").children].forEach((btn,i)=>{
      const percent=total?regional[i]/total*100:0;
      btn.querySelector("b").textContent=fmt(regional[i])+"M";
      btn.lastChild.textContent=percent.toFixed(1)+"%";
      $("region-strip").children[i].style.width=percent+"%";
      press(btn,i===market);
    });
    explainChart("regions","Regional sales mix",
      "Each colored segment represents a region’s share of all regional sales for the selected releases. Individual sales figures are rounded, so their sum may differ slightly from the reported global total.",
      total?"Largest market: "+peakLabel(names.slice(0,4),regional):"No regional sales here.");
    explainChart("globe-hint","Market globe",
      "Larger markers mean more copies sold. Each marker represents a market, not a city. Rest of world combines many territories and is available in the list. Choose a region to update the timeline and rankings.",
      scope()+" · "+fmt(rows.length)+" releases · "+names[market]+" sales of "+fmt(sum(rows,measure()))+"M copies.","Explain this globe");
    updateMap(regional);renderTimeline();rank();
  }
  function apply(){
    stop();
    const active=filters.map(([id,k])=>[$(id).value,k]);
    filtered=catalog.filter(r=>active.every(([v,k])=>!v||r[k]===v));
    draw();
  }
  for(const [id,k] of filters){
    for(const value of [...new Set(catalog.map(r=>r[k]))].sort())$(id).add(new Option(value,value));
    $(id).onchange=apply;
  }
  $("studio-reset").onclick=()=>{
    for(const [id] of filters)$(id).value="";
    $("find-leader").value="";
    $("speed").value="900";
    year="all";market=4;
    $("group-tabs").firstElementChild.click();
    apply();
    if(ready)Plotly.relayout(globe,{"geo.projection.rotation.lon":-43,"geo.projection.rotation.lat":32});
  };
  apply();
})();
