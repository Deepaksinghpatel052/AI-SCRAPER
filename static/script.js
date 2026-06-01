// Current download filename — set when scraping completes
let currentFilename = null;

// Running counters for the stats row
const counts = { total: 0, high: 0, medium: 0, low: 0 };

/**
 * Collect form values and start a scraping job.
 * Sends a POST /scrape request, then opens an SSE stream for real-time updates.
 */
async function startScrape() {
  // Collect selected categories
  const checked = [...document.querySelectorAll('input[name="category"]:checked')];
  if (checked.length === 0) {
    alert("Please select at least one category.");
    return;
  }

  const payload = {
    location:     document.getElementById("location").value.trim(),
    location_lat: parseFloat(document.getElementById("location_lat").value),
    location_lng: parseFloat(document.getElementById("location_lng").value),
    radius:       parseInt(document.getElementById("radius").value),
    max_results:  parseInt(document.getElementById("max_results").value),
    categories:   checked.map(c => c.value),
  };

  // Reset UI state
  resetUI();
  setLoading(true);

  // Show progress section
  document.getElementById("progress-section").classList.remove("hidden");

  try {
    // Start the scraping job
    const res  = await fetch("/scrape", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload),
    });
    const { job_id } = await res.json();

    // Connect to SSE stream for real-time updates
    connectSSE(job_id);

  } catch (err) {
    alert("Failed to start scraping: " + err.message);
    setLoading(false);
  }
}

/**
 * Open an SSE connection and handle incoming lead events.
 * Updates the UI in real time as each lead is processed.
 */
function connectSSE(jobId) {
  const source = new EventSource(`/stream/${jobId}`);

  source.onmessage = (event) => {
    const msg = JSON.parse(event.data);

    if (msg.type === "lead") {
      appendLead(msg.data);
      updateCounts(msg.data.priority_label);
    }

    if (msg.type === "done") {
      currentFilename = msg.filename;
      showDone(msg.total);
      setLoading(false);
      source.close();
    }

    if (msg.type === "error") {
      alert("Error: " + msg.message);
      setLoading(false);
      source.close();
    }
  };

  source.onerror = () => {
    source.close();
    setLoading(false);
  };
}

/**
 * Add a single lead card to the live results list.
 */
function appendLead(lead) {
  const list = document.getElementById("lead-list");

  // Determine badge class from priority label
  let badgeClass = "badge-low";
  if (lead.priority_label && lead.priority_label.includes("HIGH"))   badgeClass = "badge-high";
  if (lead.priority_label && lead.priority_label.includes("MEDIUM")) badgeClass = "badge-medium";

  const item = document.createElement("div");
  item.className = "lead-item";
  item.innerHTML = `
    <span class="lead-badge ${badgeClass}">${lead.priority_label || "—"}</span>
    <div class="lead-info">
      <div class="lead-name">${lead.name || "—"}</div>
      <div class="lead-meta">
        ${lead.category} &nbsp;•&nbsp; ⭐ ${lead.rating || "—"} (${lead.total_reviews || 0} reviews)
        &nbsp;•&nbsp; ${lead.address || ""}
      </div>
      ${lead.weakness ? `<div class="lead-weakness">${lead.weakness}</div>` : ""}
    </div>
    <span class="lead-score">${lead.priority_score}/10</span>
  `;

  list.prepend(item);

  // Auto-scroll to top so newest lead is always visible
  list.scrollTop = 0;
}

/**
 * Increment the stats counters based on priority label.
 */
function updateCounts(label) {
  counts.total++;
  if (label && label.includes("HIGH"))   counts.high++;
  if (label && label.includes("MEDIUM")) counts.medium++;
  if (label && label.includes("LOW"))    counts.low++;

  document.getElementById("count-total").textContent  = counts.total;
  document.getElementById("count-high").textContent   = counts.high;
  document.getElementById("count-medium").textContent = counts.medium;
  document.getElementById("count-low").textContent    = counts.low;
}

/**
 * Show the completion section with total count and activate download button.
 */
function showDone(total) {
  const section = document.getElementById("done-section");
  section.classList.remove("hidden");
  document.getElementById("done-message").textContent =
    `${total} leads processed and saved to CSV.`;
}

/**
 * Trigger CSV file download.
 */
function downloadCSV() {
  if (!currentFilename) return;
  const link = document.createElement("a");
  link.href = `/download/${currentFilename}`;
  link.download = currentFilename;
  link.click();
}

/**
 * Toggle the loading state — disables the start button and shows a spinner.
 */
function setLoading(loading) {
  const btn     = document.getElementById("start-btn");
  const text    = document.getElementById("btn-text");
  const spinner = document.getElementById("btn-spinner");

  btn.disabled = loading;
  text.textContent = loading ? "Scraping..." : "Start Scraping";
  spinner.classList.toggle("hidden", !loading);
}

/**
 * Reset counters and clear the lead list before a new run.
 */
function resetUI() {
  counts.total = counts.high = counts.medium = counts.low = 0;
  ["count-total","count-high","count-medium","count-low"].forEach(id => {
    document.getElementById(id).textContent = "0";
  });
  document.getElementById("lead-list").innerHTML = "";
  document.getElementById("done-section").classList.add("hidden");
  currentFilename = null;
}
