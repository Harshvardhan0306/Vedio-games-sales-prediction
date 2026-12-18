(() => {
  const $ = id => document.getElementById(id);
  const mint = "#37d6bb", blue = "#5ba4ff", violet = "#aa87ff", pink = "#ff789b";
  const grid = "rgba(129,160,204,.16)";
  const axis = {gridcolor:grid,zerolinecolor:"#778ba4",automargin:true};
  function plot(id,data,layout={}) {
    const target=$(id);
    if(!data.length){
      Plotly.purge(target);
      target.textContent="No matching releases. Try changing the filters.";
      return;
    }
    if(!target.data)target.textContent="";
    return Plotly.newPlot(target,data,{
      paper_bgcolor:"transparent",plot_bgcolor:"transparent",
      font:{family:"Inter, sans-serif",color:themeInk(),size:11},
      margin:{t:20,b:45,r:25,l:52},showlegend:false,
      ...layout,xaxis:{...axis,...layout.xaxis},yaxis:{...axis,...layout.yaxis}
    },{displayModeBar:false,responsive:true});
  }
  function bars(id,labels,values,unit,color=mint) {
    const reverse=a=>a.slice().reverse();
    plot(id,[{type:"bar",orientation:"h",x:reverse(values),y:reverse(labels),
      marker:{color:Array.isArray(color)?reverse(color):color},
      hovertemplate:"%{y}<br>%{x:.3f} "+unit+"<extra></extra>"}],
      {xaxis:{title:unit},yaxis:{type:"category",showgrid:false}});
  }
  if($("model-data")){
    const models=JSON.parse($("model-data").textContent);
    const cards=[...$("contenders").children];
    let current=models[0];
    function compare(){
      const metric=$("score-choice").value;
      const r2=metric==="R²";
      const key=metric==="MSE"?"rmse":r2?"r2":metric.toLowerCase();
      const unit=r2?"R²":metric==="MSE"?"Squared millions of copies":"Millions of copies";
      const detail={"R²":"Higher is better. Zero is the mean prediction baseline.","MAE":"Average absolute miss. Lower is better.","RMSE":"Large misses count more. Lower is better.","MSE":"Average squared miss. Lower is better."};
      $("score-help").textContent=detail[metric]+" Select a model card to inspect its results.";
      const traces=["Cross-validation","Holdout"].map((name,i)=>({
        type:"bar",orientation:"h",name,y:models.map(m=>m.name),
        x:models.map(m=>{
          const value=i?m.holdout_metrics[key]:m[r2?"cv_r2_mean":"cv_"+key];
          return metric==="MSE"?value**2:value;
        }),marker:{color:i?blue:mint,opacity:models.map(m=>m===current?1:.67)},
        hovertemplate:"%{y} · "+metric+" %{x:.3f}<extra>"+name+"</extra>"
      }));
      const index=models.indexOf(current);
      const [cv,test]=traces.map(t=>t.x[index]);
      const best=Math[r2?"max":"min"](...traces[1].x);
      const definition={"R²":"R² measures how much variation in sales the model explains. Negative values mean it performed worse than predicting the mean.","MAE":"MAE averages the size of each miss in millions of copies, ignoring its direction.","RMSE":"RMSE squares the misses before averaging and takes the square root. Large mistakes weigh more heavily.","MSE":"MSE averages squared misses in squared millions of copies. A few large misses can dominate."};
      explainChart("scores","Model comparison by "+metric,
        definition[metric]+" Teal shows five training folds and blue shows a separate set of unseen titles. "+(r2?"Higher":"Lower")+" is better.",
        current.name+" scored "+cv.toFixed(3)+" in validation and "+test.toFixed(3)+" on the holdout. "+models[traces[1].x.indexOf(best)].name+" had the best holdout "+metric+" ("+best.toFixed(3)+"). The default model was chosen using validation R².");
      plot("scores",traces,{showlegend:true,barmode:"group",legend:{orientation:"h",y:1.02,yanchor:"bottom",x:0},margin:{t:56,b:44,l:52,r:25},
        xaxis:{title:unit},yaxis:{autorange:"reversed",showgrid:false}});
    }
    function diagnose(){
      const {actual,predicted}=current.actual_vs_predicted;
      const log=$("axis-choice").value==="log";
      const scale=v=>log?Math.max(.001,v):v;
      const bounds=[log ? .001 : 0,Math.max(...actual,...predicted)];
      const salesAxis={dtick:log?1:undefined,type:log?"log":"linear",range:log?bounds.map(Math.log10):bounds};
      $("test-info").textContent=actual.length.toLocaleString()+" held-out releases · Average absolute error "+Math.round(current.holdout_metrics.mae*1e6).toLocaleString()+" copies."+(log?" Log spacing separates smaller releases. Estimates below 1,000 copies sit at the lower edge.":"");
      const within=actual.filter((a,i)=>Math.abs(a-predicted[i])<=.1).length;
      explainChart("observed","Actual versus predicted sales",
        "Each dot is a held-out release. Read actual sales across and predicted sales up. Dots below the pink line are underestimates. "+(log?"Equal steps represent tenfold increases.":"Equal steps represent equal numbers of copies."),
        current.name+" came within 100,000 copies for "+chartNumber(within)+" of "+chartNumber(actual.length)+" releases ("+(100*within/actual.length).toFixed(1)+"%).");
      plot("observed",[
        {type:"scatter",mode:"lines",x:bounds,y:bounds,line:{dash:"dot",color:pink},hoverinfo:"skip"},
        {type:"scatter",mode:"markers",x:actual.map(scale),y:predicted.map(scale),customdata:predicted,
          marker:{size:5,color:mint,opacity:.55},hovertemplate:"Actual %{x:.3f}M<br>Predicted %{customdata:.3f}M<extra></extra>"}
      ],{xaxis:{...salesAxis,title:"Actual (M copies)"},yaxis:{...salesAxis,title:"Predicted (M copies)"}});
    }
    function select(index){
      current=models[index];
      cards.forEach((b,i)=>b.setAttribute("aria-pressed",i===index));
      $("diagnostic").textContent=current.name+" · Test results";
      document.querySelector("[data-focus]").textContent=current.name;
      const linear=current.name==="Linear Regression";
      $("feature-help").textContent="Top eight inputs by "+(linear?"absolute coefficient. Input scales affect these values.":"model importance. Higher means more influence on splits.");
      const items=current.feature_importance.slice(0,8);
      const top=items[0];
      const featureName=i=>i.feature.replace("num__Year","Release year").replace(/^cat__/,"").replace(/^title__/,"Title · ").replaceAll("_"," ");
      explainChart("signals","Feature importance",
        (linear?"Longer bars mean a larger absolute coefficient on the transformed sales scale. Input units matter, and the sign is hidden.":"Longer bars mean the model gave that input more weight when splitting the data. The eight displayed inputs are part of the full set.")+" Importance alone cannot tell you whether a change will increase sales.",
        top?current.name+" gives the largest displayed weight to "+featureName(top)+" ("+chartNumber(top.importance*(linear?1:100))+(linear?"":"%")+").":"No feature weights available.");
      bars("signals",items.map(featureName),
        items.map(i=>i.importance*(linear?1:100)),linear?"Absolute coefficient":"Importance (%)",violet);
      const errors=current.residuals;
      const under=errors.filter(x=>x>0).length;
      $("residual-help").textContent=under.toLocaleString()+" underestimates lie to the right of zero. Outer bins include all errors beyond ±2M.";
      const counts=Array(22).fill(0);
      errors.forEach(x=>counts[Math.max(0,Math.min(21,Math.floor(x*5)+11))]++);
      const labels=counts.map((_,i)=>i===0?"Below −2":i===21?"2+":((i-11)/5).toFixed(1)+" to "+((i-10)/5).toFixed(1));
      const over=errors.filter(x=>x<0).length;
      explainChart("errors","Residuals",
        "A residual is actual sales minus the forecast. Blue bars on the left count overestimates. Teal bars start at zero. Each central bar spans 200,000 copies, and the two end bars collect extreme misses.",
        current.name+" overestimated "+chartNumber(over)+" releases and underestimated "+chartNumber(under)+". "+chartNumber(errors.length-over-under)+" matched exactly. "+chartNumber(errors.filter(x=>Math.abs(x)>=1).length)+" missed by at least one million copies.");
      plot("errors",[{type:"bar",x:counts.map((_,i)=>(i-10.5)/5),y:counts,customdata:labels,
        marker:{color:counts.map((_,i)=>i<11?blue:mint)},hovertemplate:"%{customdata}M<br>%{y:,} releases<extra></extra>"}],
        {bargap:.06,xaxis:{title:"Actual − predicted (M copies)"},yaxis:{title:"Releases"}});
      compare();
      diagnose();
    }
    cards.forEach((b,i)=>b.onclick=()=>select(i));
    $("score-choice").onchange=compare;
    $("axis-choice").onchange=diagnose;
    select(0);
  }
  if($("curve-data")){
    const points=JSON.parse($("curve-data").textContent);
    const traces=["training","validation"].map((key,i)=>({
      name:i?"Validation":"Training",type:"scatter",mode:"lines+markers",
      x:points.map(p=>p.percent),y:points.map(p=>Math.round(p[key]*1e6)),
      customdata:points.map(p=>p.rows),line:{width:3,color:i?mint:violet},
      marker:{size:9,symbol:i?"circle":"diamond"},
      hovertemplate:"%{x}% of training titles<br>Mean training size %{customdata:,} releases<br>MAE %{y:,} copies<extra>%{fullData.name}</extra>"
    }));
    plot("learning-curve",traces,{
      showlegend:true,legend:{orientation:"h",y:1.2},hovermode:"x unified",
      margin:{t:50,l:68,r:28,b:54},xaxis:{title:"Training titles used per fold",ticksuffix:"%",tickvals:traces[0].x},
      yaxis:{title:"Mean absolute error (copies)",rangemode:"tozero",tickformat:",d"}
    });
    const start=traces[1].y[0],end=traces[1].y.at(-1);
    explainChart("learning-curve","Learning curve",
      "Purple measures errors on training releases. Teal measures errors on titles left out of each training fold. Each point averages five folds with the same tuned settings. At 100%, each fit uses its entire training fold. The final test titles stay separate.",
      "From 10% to 100% of training titles, validation error went from "+chartNumber(start)+" to "+chartNumber(end)+" copies per release. The final gap between the lines is "+chartNumber(Math.abs(end-traces[0].y.at(-1)))+" copies. A wide gap suggests the model fits familiar titles better than new ones.");
  }
  if($("missing-values")){
    const profile=window.DATASET_PROFILE;
    const entries=Object.entries(profile.missing).filter(([,n])=>n>0).sort((a,b)=>a[1]-b[1]);
    plot("missing-values",entries.length?[{
      type:"bar",orientation:"h",x:entries.map(([,n])=>n),y:entries.map(([name])=>name),
      marker:{color:entries.map((_,i)=>i%2?violet:mint)},
      text:entries.map(([,n])=>chartNumber(n)+" · "+(100*n/profile.rows).toFixed(2)+"%"),
      textposition:"outside",cliponaxis:false,hovertemplate:"%{y}<br>%{x:,} missing cells<extra></extra>"
    }]:[],{margin:{t:5,l:78,r:108,b:45},bargap:.42,xaxis:{title:"Missing cells",rangemode:"tozero"},yaxis:{showgrid:false}});
    explainChart("missing-values","Missing values",
      "Each bar counts blank cells in one column before preprocessing. The percentage uses all "+chartNumber(profile.rows)+" releases. A release can have more than one missing field.",
      chartNumber(profile.total_missing)+" missing cells across "+entries.length+" columns. The other "+(profile.columns-entries.length)+" columns are complete.");
  }
  if($("correlations")){
    const {z}=window.DATASET_PROFILE.correlation;
    const names=["Year","N. America","Europe","Japan","Other","Global"];
    const global=z.at(-1);
    explainChart("correlations","Sales correlations",
      "Pick a row and column. Teal values near +1 rise together, pink values near −1 move in opposite directions and dark cells near zero show little linear association. The diagonal compares each variable with itself.",
      "Release year and global sales have a correlation of "+global[0]+". Year comparisons exclude missing years. The strongest regional link to global sales is "+peakLabel(names.slice(1,5),global.slice(1,5),"")+" Each region contributes to the total, so this relationship is partly built in.");
    plot("correlations",[{type:"heatmap",x:names,y:names,z,zmin:-1,zmax:1,
      colorscale:[[0,"#a13662"],[.5,"#172644"],[1,"#08786f"]],xgap:3,ygap:3,
      texttemplate:"%{z:.2f}",textfont:{color:"white"},showscale:false,
      hovertemplate:"%{y} × %{x}<br>Correlation %{z:.2f}<extra></extra>"}],
      {yaxis:{autorange:"reversed"},margin:{t:10,l:75,r:8,b:48}});
  }
  window.addEventListener("sales:update",({detail:d})=>{
    const {years,sales}=d.yearly;
    let insight=$("market-insight");
    if(!insight){
      insight=document.createElement("aside");
      insight.id="market-insight";
      insight.className="market-insight";
      insight.setAttribute("aria-live","polite");
      $("analytics-filters").after(insight);
    }
    insight.hidden=!d.count;
    if(d.count){
      const ordered=d.distribution.slice().sort((a,b)=>b-a);
      const topCount=Math.ceil(d.count*.1);
      const share=100*ordered.slice(0,topCount).reduce((a,b)=>a+b,0)/d.kpis.total_global_sales;
      const hits=ordered.filter(v=>v>=1).length;
      const insightText=d.count>=10?
        "The top "+chartNumber(topCount)+" releases account for "+share.toFixed(1)+"% of sales.":
        "Average sales are "+chartNumber(d.kpis.avg_global_sales)+"M copies per release.";
      insight.textContent=insightText+" "+chartNumber(hits)+" of "+chartNumber(d.count)+" matching releases reached one million copies.";
    }
    $("timeline-note").textContent="Lifetime sales of dated releases. Coverage after 2016 is limited.";
    const count=chartNumber(d.count);
    const empty="No matching releases. Broaden the filters to see results.";
    explainChart("sales-time","Sales by release year",
      "Each point adds up lifetime global sales for matching games released that year. It does not measure purchases made during that year. Missing years are excluded and coverage after 2016 is limited.",
      years.length?"Peak release year: "+peakLabel(years,sales):"No dated releases match.");
    explainChart("a-publisher","Publisher rankings",
      "The bars rank up to ten publishers by combined global sales across all matching releases. Hover for the number of releases behind a total. Unknown groups entries without a publisher.",
      d.count?"Across "+count+" releases, the highest publisher total is "+peakLabel(d.publisher.labels,d.publisher.values):empty);
    explainChart($("sales-pairs").closest(".table-wrap"),"Platform and genre pairs",
      "Each row combines releases with the same platform and genre. Sales are lifetime copies worldwide. Select a pair to narrow the entire analysis.",
      d.count?chartNumber(d.landscape.length)+" pairs cover "+count+" releases and "+chartNumber(d.kpis.total_global_sales)+"M copies.":empty,"Explain these results");
    plot("sales-time",years.length?[{x:years,y:sales,type:"scatter",mode:"lines+markers",
      line:{color:mint,width:3},marker:{size:5},fill:"tozeroy",fillcolor:"rgba(55,214,187,.12)",
      hovertemplate:"%{x} · %{y:.2f}M copies<extra></extra>"}]:[],
      {xaxis:{title:"Release year",tickformat:"d"},yaxis:{title:"M copies",rangemode:"tozero"}});
    const menu=$("split-by");
    menu.onchange=()=>{
      const key=menu.value;
      const help=$("split-help");
      help.textContent=d.count.toLocaleString()+" matching releases";
      if(!d.count)explainChart("split-plot","Sales breakdown",empty);
      if(!d.count)return plot("split-plot",[]);
      if(key==="region"){
        const totals=["NA","EU","JP","Other"].map(k=>d.regional[k+"_Sales"]);
        explainChart("split-plot","Regional share",
          "Each slice shows the region’s share of combined regional sales for "+count+" matching releases. Rounding can make the sum differ slightly from global sales.",
          "Largest regional total: "+peakLabel(regions,totals));
        plot("split-plot",[{type:"pie",hole:.62,labels:regions,values:["NA","EU","JP","Other"].map(k=>d.regional[k+"_Sales"]),
          marker:{colors:[blue,mint,violet,pink]},textinfo:"percent",textposition:"inside",sort:false,
          hovertemplate:"%{label} · %{value:.2f}M copies<extra></extra>"}],{showlegend:true,legend:{orientation:"h",y:-.06}});
      }else if(key==="outliers"){
        help.textContent+=" · Dots are unusually high or low sales beyond the whiskers.";
        const ordered=d.distribution.slice().sort((a,b)=>a-b);
        const median=(ordered[Math.floor((ordered.length-1)/2)]+ordered[Math.floor(ordered.length/2)])/2;
        explainChart("split-plot","Sales outliers",
          "The box covers the middle half of releases. Its center line is the median. Whiskers reach the most distant observations within 1.5 box widths of either edge. Dots beyond them can be genuine hits.",
          "Across "+count+" releases the median is "+chartNumber(median)+"M copies and the largest sale is "+chartNumber(ordered.at(-1))+"M.");
        plot("split-plot",[{type:"box",x:d.distribution,name:"Sales",marker:{color:violet,size:4,opacity:.5},boxpoints:"outliers"}],{xaxis:{title:"M copies"},yaxis:{showticklabels:false}});
      }else{
        const dist=key==="distribution";
        const pairs=new Map();
        if(!dist)for(const row of d.landscape){
          const name=key==="genre"?row.Genre:row.Platform;
          pairs.set(name,(pairs.get(name)||0)+row.sales);
        }
        const sorted=[...pairs].sort((a,b)=>b[1]-a[1]);
        const x=dist?d.distribution_binned.labels:sorted.map(a=>a[0]);
        const y=dist?d.distribution_binned.counts:sorted.map(a=>a[1]);
        if(!dist)help.textContent+=" · Select a bar to filter";
        explainChart("split-plot",dist?"Sales distribution":"Sales by "+key,
          dist?"Bars count releases in sales ranges, measured in millions of copies. The ranges widen at higher sales. The last bar includes every release selling at least 10M.":"Each bar totals lifetime sales for one "+key+". A tall bar may reflect many releases or a few hits. Select one to filter.",
          (dist?"Most common range: ":"Highest sales: ")+peakLabel(x,y,dist?" releases":"M copies"));
        plot("split-plot",[{type:"bar",x,y,marker:{color:dist?violet:blue},
          hovertemplate:dist?"%{x} · %{y:,} releases<extra></extra>":"%{x} · %{y:.2f}M copies<extra></extra>"}],
          {xaxis:{type:"category",tickangle:-48},yaxis:{title:dist?"Releases":"M copies"}}).then(()=>{
            if(!dist)$("split-plot").on("plotly_click",e=>{
              const input=$("analytics-filters").elements[key];
              input.value=e.points[0].x;
              input.dispatchEvent(new Event("change",{bubbles:true}));
            });
          });
      }
    };
    menu.onchange();
  });
  window.addEventListener("prediction:reset",()=>$("forecast-panel").hidden=true);
  window.addEventListener("prediction:complete",({detail:d})=>{
    $("forecast-panel").hidden=false;
    const ref=d.references;
    const gap=Math.round((d.prediction-ref.average)*1e3)*1000;
    const population=chartNumber(ref.releases);
    explainChart("forecast-bars","Sales outlook",
      "Teal shows the "+(d.comparisons?.length?"headline":d.model)+" forecast for "+d.inputs.Name+" on "+d.inputs.Platform+". Blue is the average of all "+population+" releases. Purple marks the cutoff for the highest-selling 10% of releases.",
      "The estimate is "+(gap?"about "+chartNumber(Math.abs(gap))+" copies "+(gap>0?"above":"below")+" average":"within 500 copies of the catalog average")+" and "+(d.prediction>=ref.top_10_percent?"reaches":"falls below")+" the top 10% threshold of "+chartNumber(ref.top_10_percent)+"M copies.");
    explainChart(document.querySelector(".percentile-gauge"),"Forecast percentile",
      "The filled portion shows the share of historical releases whose recorded global sales were at or below this estimate. It measures rank, not the chance of success.",
      "About "+d.percentile+"% of "+population+" releases sold at most "+chartNumber(d.prediction)+"M copies. The historical error range reflects past model misses and cannot guarantee future sales.");
    if(d.comparisons?.length){
      const estimates=d.comparisons.map(m=>m.prediction);
      explainChart(document.querySelector(".model-prediction-table"),"Forecast comparison",
        "Each model uses the same game details. The headline forecast uses the selected model when available. It does not average the five estimates.",
        "The estimates range from "+chartNumber(Math.min(...estimates))+"M to "+chartNumber(Math.max(...estimates))+"M copies. This spread is not a confidence interval.","Explain these estimates");
    }
    bars("forecast-bars",["Forecast","Average","Top 10%"],[d.prediction,d.references.average,d.references.top_10_percent],"M copies",[mint,blue,violet]);
  });
})();

