document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebar-overlay");
  const toggle = document.getElementById("menu-toggle");

  function closeSidebar() {
    sidebar?.classList.remove("open");
    overlay?.classList.remove("show");
  }
  function openSidebar() {
    sidebar?.classList.add("open");
    overlay?.classList.add("show");
  }

  toggle?.addEventListener("click", () => {
    if (sidebar?.classList.contains("open")) closeSidebar();
    else openSidebar();
  });
  overlay?.addEventListener("click", closeSidebar);

  // Overview charts
  if (window.OVERVIEW_CHARTS) {
    const c = window.OVERVIEW_CHARTS;
    AetherCharts.line("chart-yearly", c.yearly.years, c.yearly.sales, "Global Sales");
    AetherCharts.bar("chart-genre", c.genre.labels, c.genre.values, "Genre");
    AetherCharts.bar("chart-platform", c.platform.labels, c.platform.values, "Platform", "#4da3ff");
    AetherCharts.bar("chart-publisher", c.publisher.labels, c.publisher.values, "Publisher");
    AetherCharts.pie(
      "chart-regional",
      Object.keys(c.regional),
      Object.values(c.regional)
    );
  }

  // Analytics page
  const analyticsRoot = document.getElementById("analytics-root");
  if (analyticsRoot) {
    const form = document.getElementById("analytics-filters");
    async function refreshAnalytics() {
      const params = new URLSearchParams(new FormData(form));
      ["platform", "genre", "publisher"].forEach((k) => {
        if (!params.get(k)) params.delete(k);
      });
      const res = await fetch(`/api/analytics?${params.toString()}`);
      const data = await res.json();
      document.getElementById("analytics-count").textContent = `${data.count.toLocaleString()} games`;
      AetherCharts.bar("a-platform", data.platform.labels, data.platform.values);
      AetherCharts.bar("a-genre", data.genre.labels, data.genre.values, "", "#4da3ff");
      AetherCharts.bar("a-publisher", data.publisher.labels, data.publisher.values);
      AetherCharts.line("a-yearly", data.yearly.years, data.yearly.sales);
      AetherCharts.pie("a-regional", Object.keys(data.regional), Object.values(data.regional));
      AetherCharts.hist("a-dist", data.distribution);
    }
    form.addEventListener("change", refreshAnalytics);
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      refreshAnalytics();
    });
    refreshAnalytics();
  }

  // Explorer page
  const explorerRoot = document.getElementById("explorer-root");
  if (explorerRoot) {
    let page = 1;
    let sortBy = "Global_Sales";
    let sortDir = "desc";
    const form = document.getElementById("explorer-filters");
    const tbody = document.querySelector("#games-table tbody");
    const meta = document.getElementById("explorer-meta");

    async function loadGames() {
      const params = new URLSearchParams(new FormData(form));
      params.set("page", page);
      params.set("page_size", "20");
      params.set("sort_by", sortBy);
      params.set("sort_dir", sortDir);
      ["platform", "genre", "publisher"].forEach((k) => {
        if (!params.get(k)) params.delete(k);
      });
      tbody.innerHTML = `<tr><td colspan="8"><div class="skeleton" style="height:18px"></div></td></tr>`;
      const res = await fetch(`/api/games?${params.toString()}`);
      const data = await res.json();
      meta.textContent = `${data.total.toLocaleString()} results · page ${data.page} / ${data.pages || 1}`;
      if (!data.rows.length) {
        tbody.innerHTML = `<tr><td colspan="8" class="empty-state">No games match these filters.</td></tr>`;
        return;
      }
      tbody.innerHTML = data.rows
        .map(
          (r) => `<tr>
            <td title="${r.Name}">${r.Name.length > 42 ? r.Name.slice(0, 42) + "…" : r.Name}</td>
            <td>${r.Platform}</td>
            <td>${r.Year ?? "—"}</td>
            <td>${r.Genre}</td>
            <td>${r.Publisher}</td>
            <td class="num">${Number(r.NA_Sales).toFixed(2)}</td>
            <td class="num">${Number(r.EU_Sales).toFixed(2)}</td>
            <td class="num">${Number(r.Global_Sales).toFixed(2)}</td>
          </tr>`
        )
        .join("");
      document.getElementById("prev-page").disabled = data.page <= 1;
      document.getElementById("next-page").disabled = data.page >= data.pages;
    }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      page = 1;
      loadGames();
    });
    form.addEventListener("change", () => {
      page = 1;
      loadGames();
    });
    document.getElementById("prev-page")?.addEventListener("click", () => {
      page = Math.max(1, page - 1);
      loadGames();
    });
    document.getElementById("next-page")?.addEventListener("click", () => {
      page += 1;
      loadGames();
    });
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

  // Prediction page
  const predictForm = document.getElementById("predict-form");
  if (predictForm) {
    const resultBox = document.getElementById("predict-result");
    predictForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData(predictForm);
      const payload = {
        Platform: fd.get("Platform"),
        Year: fd.get("Year"),
        Genre: fd.get("Genre"),
        Publisher: fd.get("Publisher"),
      };
      resultBox.innerHTML = `<div class="loading-state">Running model… <div class="skeleton" style="height:28px;margin-top:12px"></div></div>`;
      const btn = predictForm.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        const res = await fetch("/api/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Prediction failed");

        const hist = data.history || {};
        const top = (hist.top || [])
          .map(
            (g) =>
              `<li><strong>${g.Name}</strong> (${g.Year ?? "—"}) — ${Number(g.Global_Sales).toFixed(2)}M</li>`
          )
          .join("");
        const feats = (data.feature_importance || [])
          .slice(0, 6)
          .map(
            (f) =>
              `<span class="pill">${f.feature.replace(/^(num|cat)__/, "")}</span>`
          )
          .join("");

        resultBox.innerHTML = `
          <div class="big">${data.prediction.toFixed(3)}M</div>
          <div class="unit">Predicted global sales · millions of copies</div>
          <div class="pill-row" style="margin-top:0.8rem">
            <span class="pill">${data.inputs.Platform}</span>
            <span class="pill">${data.inputs.Year}</span>
            <span class="pill">${data.inputs.Genre}</span>
            <span class="pill">${data.inputs.Publisher}</span>
            <span class="pill">Model: ${data.model || "—"}</span>
          </div>
          <div style="margin-top:1rem;color:var(--muted);font-size:0.88rem">
            ${
              hist.count
                ? `Comparable titles in dataset: <strong style="color:var(--text)">${hist.count}</strong>
                   · mean ${hist.mean?.toFixed(2)}M · median ${hist.median?.toFixed(2)}M · 75th ${hist.p75?.toFixed(2)}M`
                : "No close historical matches found for this combination."
            }
          </div>
          ${top ? `<ul style="margin:0.7rem 0 0;padding-left:1.1rem;color:var(--muted);font-size:0.85rem">${top}</ul>` : ""}
          ${feats ? `<div style="margin-top:1rem"><div class="hint">Top model signal features</div><div class="pill-row">${feats}</div></div>` : ""}
        `;
        if (data.feature_importance?.length) {
          AetherCharts.importance("chart-pred-importance", data.feature_importance);
        }
      } catch (err) {
        resultBox.innerHTML = `<div class="error-state">${err.message}</div>`;
      } finally {
        btn.disabled = false;
      }
    });
  }

  // Performance page
  if (window.MODEL_METRICS && Object.keys(window.MODEL_METRICS).length) {
    const m = window.MODEL_METRICS;
    const names = Object.keys(m.models || {});
    const cv = names.map((n) => m.models[n].cv_r2_mean);
    const test = names.map((n) => m.models[n].test_before_tuning.r2);
    AetherCharts.modelCompare("chart-model-compare", names, cv, test);
    if (m.actual_vs_predicted) {
      AetherCharts.scatter(
        "chart-actual-pred",
        m.actual_vs_predicted.actual,
        m.actual_vs_predicted.predicted
      );
    }
    if (m.residuals) AetherCharts.residualHist("chart-residuals", m.residuals);
    if (m.feature_importance?.length) {
      AetherCharts.importance("chart-importance", m.feature_importance);
    }
  }
});
