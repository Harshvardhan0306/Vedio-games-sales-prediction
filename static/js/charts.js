/* Shared Plotly chart helpers — dark analytics theme */
window.AetherCharts = (function () {
  const layoutBase = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: "#8b9bb4", family: "Sora, sans-serif", size: 12 },
    margin: { t: 28, r: 18, b: 48, l: 52 },
    xaxis: { gridcolor: "rgba(125,211,252,0.08)", zeroline: false },
    yaxis: { gridcolor: "rgba(125,211,252,0.08)", zeroline: false },
    legend: { orientation: "h", y: 1.12 },
  };

  const cyan = "#3dd6c6";
  const blue = "#4da3ff";
  const palette = [cyan, blue, "#7dd3fc", "#34d399", "#a78bfa", "#fbbf24", "#fb7185"];

  function mergeLayout(extra) {
    return Object.assign({}, layoutBase, extra || {});
  }

  function bar(el, labels, values, name, color) {
    Plotly.newPlot(
      el,
      [{
        type: "bar",
        x: labels,
        y: values,
        name: name || "",
        marker: { color: color || cyan, line: { width: 0 } },
        hovertemplate: "%{x}<br>%{y:.2f}M<extra></extra>",
      }],
      mergeLayout({}),
      { responsive: true, displayModeBar: false }
    );
  }

  function line(el, x, y, name) {
    Plotly.newPlot(
      el,
      [{
        type: "scatter",
        mode: "lines",
        x,
        y,
        name: name || "Sales",
        line: { color: cyan, width: 2.4 },
        fill: "tozeroy",
        fillcolor: "rgba(61,214,198,0.12)",
        hovertemplate: "%{x}<br>%{y:.2f}M<extra></extra>",
      }],
      mergeLayout({}),
      { responsive: true, displayModeBar: false }
    );
  }

  function pie(el, labels, values) {
    Plotly.newPlot(
      el,
      [{
        type: "pie",
        labels,
        values,
        hole: 0.58,
        marker: { colors: palette },
        textinfo: "percent",
        hovertemplate: "%{label}<br>%{value:.2f}M (%{percent})<extra></extra>",
      }],
      mergeLayout({ margin: { t: 20, r: 10, b: 20, l: 10 }, showlegend: true }),
      { responsive: true, displayModeBar: false }
    );
  }

  function hist(el, values) {
    Plotly.newPlot(
      el,
      [{
        type: "histogram",
        x: values,
        nbinsx: 40,
        marker: { color: blue },
        hovertemplate: "Sales %{x:.2f}M<br>Count %{y}<extra></extra>",
      }],
      mergeLayout({ xaxis: { title: "Global Sales (M, clipped)", gridcolor: "rgba(125,211,252,0.08)" } }),
      { responsive: true, displayModeBar: false }
    );
  }

  function scatter(el, x, y) {
    const maxVal = Math.max(...x, ...y, 1);
    Plotly.newPlot(
      el,
      [
        {
          type: "scatter",
          mode: "markers",
          x,
          y,
          marker: { color: cyan, size: 7, opacity: 0.55 },
          name: "Predictions",
          hovertemplate: "Actual %{x:.2f}M<br>Predicted %{y:.2f}M<extra></extra>",
        },
        {
          type: "scatter",
          mode: "lines",
          x: [0, maxVal],
          y: [0, maxVal],
          line: { color: "#fb7185", dash: "dash", width: 1.5 },
          name: "Ideal",
          hoverinfo: "skip",
        },
      ],
      mergeLayout({
        xaxis: { title: "Actual", gridcolor: "rgba(125,211,252,0.08)" },
        yaxis: { title: "Predicted", gridcolor: "rgba(125,211,252,0.08)" },
      }),
      { responsive: true, displayModeBar: false }
    );
  }

  function residualHist(el, residuals) {
    Plotly.newPlot(
      el,
      [{
        type: "histogram",
        x: residuals,
        nbinsx: 40,
        marker: { color: "#a78bfa" },
        hovertemplate: "Residual %{x:.2f}<br>Count %{y}<extra></extra>",
      }],
      mergeLayout({ xaxis: { title: "Actual − Predicted", gridcolor: "rgba(125,211,252,0.08)" } }),
      { responsive: true, displayModeBar: false }
    );
  }

  function modelCompare(el, names, cv, testR2) {
    Plotly.newPlot(
      el,
      [
        {
          type: "bar",
          name: "CV R²",
          x: names,
          y: cv,
          marker: { color: cyan },
        },
        {
          type: "bar",
          name: "Test R² (pre-tune)",
          x: names,
          y: testR2,
          marker: { color: blue },
        },
      ],
      mergeLayout({ barmode: "group" }),
      { responsive: true, displayModeBar: false }
    );
  }

  function importance(el, items) {
    const labels = items.map((i) => i.feature.replace(/^(num|cat)__/, "")).reverse();
    const values = items.map((i) => i.importance).reverse();
    Plotly.newPlot(
      el,
      [{
        type: "bar",
        orientation: "h",
        x: values,
        y: labels,
        marker: { color: cyan },
        hovertemplate: "%{y}<br>%{x:.4f}<extra></extra>",
      }],
      mergeLayout({ margin: { t: 20, r: 20, b: 40, l: 160 } }),
      { responsive: true, displayModeBar: false }
    );
  }

  return { bar, line, pie, hist, scatter, residualHist, modelCompare, importance };
})();
