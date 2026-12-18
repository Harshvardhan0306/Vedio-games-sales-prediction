// Keep explanations outside Plotly's redraw area and preserve their open state.
function explainChart(anchor, name, reading, finding, label="Explain this chart") {
  const node=typeof anchor==="string"?document.getElementById(anchor):anchor;
  let panel=node.nextElementSibling;
  if(!panel?.classList.contains("chart-guide")){
    panel=document.createElement("details");
    panel.className="chart-guide";
    panel.innerHTML="<summary></summary><p></p><p></p>";
    node.after(panel);
  }
  const [button,how,result]=panel.children;
  button.textContent=label;
  button.setAttribute("aria-label",label+" · "+name);
  how.textContent=reading;
  result.textContent=finding||"";
  result.hidden=!finding;
}
function chartNumber(n){
  return Number(n).toLocaleString("en-US",{maximumFractionDigits:3});
}
function peakLabel(labels,values,unit="M copies"){
  if(!values.length)return "No matching data.";
  const max=Math.max(...values);
  const leaders=labels.filter((_,i)=>values[i]===max);
  return leaders.slice(0,3).join(", ")+(leaders.length>3?" and "+(leaders.length-3)+" more":"")+" — "+chartNumber(max)+unit+(leaders.length>1?" each":"")+".";
}

/* Shared Plotly chart helpers */
window.SalesCharts = (function () {
  const layoutBase = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: "#8299ab", family: "Space Grotesk, sans-serif", size: 12 },
    margin: { t: 28, r: 18, b: 48, l: 52 },
    xaxis: { gridcolor: "rgba(125,211,252,0.08)", zeroline: false },
    yaxis: { gridcolor: "rgba(125,211,252,0.08)", zeroline: false },
    legend: { orientation: "h", y: 1.12 },
  };

  const cyan = "#3dd6c6";
  const blue = "#4da3ff";
  const palette = [cyan, blue, "#7dd3fc", "#34d399", "#a78bfa", "#fbbf24", "#fb7185"];

  const REGION_LABELS = {
    NA_Sales: "North America",
    EU_Sales: "Europe",
    JP_Sales: "Japan",
    Other_Sales: "Rest of world",
    Global_Sales: "Global Sales",
  };

  function formatRegionLabel(raw) {
    return REGION_LABELS[raw] || String(raw || "");
  }

  function salesScale() {
    return { factor: 1, unit: "M copies" };
  }

  function formatSales(value, scale = { factor: 1, unit: "M copies" }) {
    return `${(Number(value) * scale.factor).toLocaleString("en-IN", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })} ${scale.unit}`;
  }

  function shortBarLabel(value) {
    const num = Number(value) || 0;
    if (num >= 100) return `${Math.round(num).toLocaleString("en-US")}M`;
    if (num >= 10) return `${num.toFixed(1)}M`;
    return `${num.toFixed(2)}M`;
  }

  function mergeLayout(extra) {
    const styles = getComputedStyle(document.documentElement);
    const themeLayout = {
      ...layoutBase,
      font: { ...layoutBase.font, color: styles.getPropertyValue("--muted").trim() || layoutBase.font.color },
      xaxis: { ...layoutBase.xaxis, gridcolor: styles.getPropertyValue("--border").trim() || layoutBase.xaxis.gridcolor },
      yaxis: { ...layoutBase.yaxis, gridcolor: styles.getPropertyValue("--border").trim() || layoutBase.yaxis.gridcolor },
    };
    return Object.assign(themeLayout, extra || {});
  }

  function publisherBar(el, labels, values, counts, options = {}) {
    const chart = document.getElementById(el);
    if (!chart) return;
    const scale = salesScale();
    const longest = Math.max(12, ...labels.map((l) => String(l).length));
    const leftMargin = Math.min(210, chart.clientWidth * .42, Math.max(80, Math.round(longest * 7.2)));
    const hasCounts = Array.isArray(counts) && counts.length === labels.length;
    const custom = values.map((value, index) => [
      formatSales(value, scale),
      hasCounts ? counts[index] : null,
      shortBarLabel(value), labels[index],
    ]);
    Plotly.newPlot(
      chart,
      [{
        type: "bar",
        orientation: "h",
        x: values.map((value) => value * scale.factor),
        y: labels,
        customdata: custom,
        marker: { color: options.color || cyan, line: { width: 0 } },
        texttemplate: "%{customdata[2]}",
        textposition: "outside",
        cliponaxis: false,
        hovertemplate: hasCounts
          ? "%{customdata[3]}<br>%{customdata[1]:,} games · %{customdata[0]}<extra></extra>"
          : "%{y}<br>%{customdata[0]}<extra></extra>",
      }],
      mergeLayout({
        margin: { t: 12, r: 55, b: 42, l: leftMargin },
        xaxis: { gridcolor: "rgba(125,211,252,0.08)", zeroline: false, rangemode: "tozero", title: scale.unit },
        yaxis: { gridcolor: "rgba(0,0,0,0)", zeroline: false, autorange: "reversed", tickvals:labels, ticktext:labels.map(label=>label.length*6.6>leftMargin ? label.slice(0,Math.floor(leftMargin/6.6)-2)+"…":label), automargin: false },
        showlegend: false,
      }),
      { responsive: true, displayModeBar: false }
    ).then(() => {
      if (options.onClick) {
        chart.on("plotly_click", (event) => {
          const point = event.points?.[0];
          if (point) options.onClick(point.y, point.pointIndex);
        });
      }
      if (hasCounts && !options.disableClickTooltip) {
        const tooltip = getPublisherTooltip();
        chart.on("plotly_click", (event) => {
          const point = event.points[0];
          const count = Number(point.customdata[1]).toLocaleString("en-IN");
          tooltip.textContent = `${point.customdata[3]}\n${count} games · ${point.customdata[0]}`;
          tooltip.style.left = `${Math.min(event.event.clientX + 12, window.innerWidth - 250)}px`;
          tooltip.style.top = `${Math.min(event.event.clientY + 12, window.innerHeight - 80)}px`;
          tooltip.hidden = false;
        });
        chart.on("plotly_clickannotation", () => { tooltip.hidden = true; });
        chart.addEventListener("mouseleave", () => { tooltip.hidden = true; });
      }
    });
  }

  function getPublisherTooltip() {
    let tooltip = document.getElementById("publisher-chart-tooltip");
    if (!tooltip) {
      tooltip = document.createElement("div");
      tooltip.id = "publisher-chart-tooltip";
      tooltip.className = "publisher-chart-tooltip";
      tooltip.hidden = true;
      document.body.appendChild(tooltip);
    }
    return tooltip;
  }

  function compareRegionsBar(el, games) {
    const regions = ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales"];
    const regionNames = regions.map(formatRegionLabel);
    const traces = games.map((g, idx) => ({
      type: "bar",
      name: g.Name + " (" + g.Platform + ")",
      x: regionNames,
      y: regions.map((r) => Number(g[r]) || 0),
      marker: { color: palette[idx % palette.length] },
      hovertemplate: "%{x}<br>%{y:.2f}M copies<extra></extra>",
    }));
    Plotly.newPlot(
      el,
      traces,
      mergeLayout({
        barmode: "group",
        margin: { t: 28, r: 16, b: 48, l: 58 },
        yaxis: { ...layoutBase.yaxis, title: "M copies" },
      }),
      { responsive: true, displayModeBar: false }
    );
  }

  function datasetBar(el, labels, values, yTitle, color) {
    Plotly.newPlot(
      el,
      [{
        type: "bar",
        x: labels,
        y: values,
        marker: { color: color || cyan },
        hovertemplate: "%{x}<br>%{y:,} rows<extra></extra>",
      }],
      mergeLayout({
        margin: { t: 18, r: 16, b: 58, l: 58 },
        xaxis: { ...layoutBase.xaxis, tickangle: labels.length > 10 ? -25 : 0 },
        yaxis: { ...layoutBase.yaxis, title: yTitle || "Number of games" },
      }),
      { responsive: true, displayModeBar: false }
    );
  }

  return {publisherBar, compareRegionsBar, datasetBar};
})();
