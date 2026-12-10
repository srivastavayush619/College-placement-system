document.addEventListener("DOMContentLoaded", () => {
  const dataScript = document.getElementById("analytics-chart-data");
  if (!dataScript || typeof Chart === "undefined") {
    return;
  }

  let payload;
  try {
    payload = JSON.parse(dataScript.textContent);
  } catch (err) {
    console.error("Failed to parse analytics JSON:", err);
    return;
  }

  const categoryColor = (cat) => {
    if (cat === "Dream") return "rgba(111, 66, 193, 0.85)";
    if (cat === "Core") return "rgba(13, 202, 240, 0.85)";
    return "rgba(108, 117, 125, 0.85)";
  };

  function applyChartThemeDefaults() {
    const isDark = document.documentElement.getAttribute("data-bs-theme") === "dark";
    Chart.defaults.color = isDark ? "#cbd5e1" : "#475569";
    Chart.defaults.borderColor = isDark ? "rgba(148, 163, 184, 0.16)" : "rgba(15, 23, 42, 0.1)";
  }

  applyChartThemeDefaults();
  const charts = [];

  // 1. Placed vs. Unplaced Students (Doughnut)
  const placedCanvas = document.getElementById("placedVsUnplacedChart");
  if (placedCanvas && payload.placed_vs_unplaced) {
    charts.push(new Chart(placedCanvas, {
      type: "doughnut",
      data: {
        labels: payload.placed_vs_unplaced.labels,
        datasets: [
          {
            data: payload.placed_vs_unplaced.data,
            backgroundColor: ["#16a34a", "#e2e8f0"],
            borderColor: ["#15803d", "#cbd5e1"],
            borderWidth: 1,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom" },
        },
      },
    }));
  }

  // 2. Students vs. Number of Jobs Offered (Bar)
  const jobsCanvas = document.getElementById("jobsOfferedChart");
  if (jobsCanvas && payload.jobs_offered) {
    charts.push(new Chart(jobsCanvas, {
      type: "bar",
      data: {
        labels: payload.jobs_offered.labels,
        datasets: [
          {
            label: "Number of Students",
            data: payload.jobs_offered.data,
            backgroundColor: ["#94a3b8", "#2563eb", "#16a34a"],
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0 },
          },
        },
      },
    }));
  }

  // 3. Category-wise Placement Breakdown (Mass, Core, Dream)
  const categoryCanvas = document.getElementById("categoryBreakdownChart");
  if (categoryCanvas && payload.category_breakdown) {
    charts.push(new Chart(categoryCanvas, {
      type: "bar",
      data: {
        labels: payload.category_breakdown.labels,
        datasets: [
          {
            label: "Placed Offers",
            data: payload.category_breakdown.offers,
            backgroundColor: ["#6c757d", "#0dcaf0", "#6f42c1"],
            borderRadius: 6,
          },
          {
            label: "Total Drives",
            data: payload.category_breakdown.drives,
            backgroundColor: "rgba(37, 99, 235, 0.25)",
            borderColor: "rgba(37, 99, 235, 0.8)",
            borderWidth: 1,
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom" },
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0 },
          },
        },
      },
    }));
  }

  // 4. Company-wise Placement Breakdown (Horizontal Bar colored by category)
  const companyCanvas = document.getElementById("companyBreakdownChart");
  if (companyCanvas && payload.company_breakdown) {
    const colors = (payload.company_breakdown.categories || []).map(categoryColor);
    charts.push(new Chart(companyCanvas, {
      type: "bar",
      data: {
        labels: payload.company_breakdown.labels,
        datasets: [
          {
            label: "Students Placed",
            data: payload.company_breakdown.placed,
            backgroundColor: colors,
            borderRadius: 6,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            beginAtZero: true,
            ticks: { precision: 0 },
          },
        },
      },
    }));
  }

  // 5. Branch-wise Placed vs. Unplaced Breakdown
  const branchCanvas = document.getElementById("branchBreakdownChart");
  if (branchCanvas && payload.branch_breakdown) {
    charts.push(new Chart(branchCanvas, {
      type: "bar",
      data: {
        labels: payload.branch_breakdown.labels,
        datasets: [
          {
            label: "Placed",
            data: payload.branch_breakdown.placed,
            backgroundColor: "#16a34a",
            borderRadius: 4,
          },
          {
            label: "Unplaced",
            data: payload.branch_breakdown.unplaced,
            backgroundColor: "#cbd5e1",
            borderRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: "bottom" },
        },
        scales: {
          x: { stacked: true },
          y: {
            stacked: true,
            beginAtZero: true,
            ticks: { precision: 0 },
          },
        },
      },
    }));
  }

  window.addEventListener("themechange", () => {
    applyChartThemeDefaults();
    charts.forEach((chart) => {
      if (chart.options.scales) {
        Object.values(chart.options.scales).forEach((scale) => {
          scale.ticks = { ...(scale.ticks || {}), color: Chart.defaults.color };
          scale.grid = { ...(scale.grid || {}), color: Chart.defaults.borderColor };
        });
      }
      if (chart.options.plugins && chart.options.plugins.legend) {
        chart.options.plugins.legend.labels = {
          ...(chart.options.plugins.legend.labels || {}),
          color: Chart.defaults.color,
        };
      }
      chart.update();
    });
  });
});
