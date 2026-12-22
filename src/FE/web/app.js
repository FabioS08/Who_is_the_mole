(() => {
  "use strict";

  const state = {
    platform: "github",
    isRunning: false,
    instagramPath: "",
    instagramKind: "",
    results: null,
    resultsByPlatform: {
      github: null,
      instagram: null,
    },
    filter: "all",
    search: "",
    sort: "index",
  };

  const els = {
    mainContent: document.getElementById("main-content"),
    appVersion: document.getElementById("app-version"),
    btnSnapshots: document.getElementById("btn-snapshots"),
    btnTheme: document.getElementById("btn-theme"),
    iconMoon: document.getElementById("icon-moon"),
    iconSun: document.getElementById("icon-sun"),

    tabGithub: document.getElementById("tab-github"),
    tabInstagram: document.getElementById("tab-instagram"),
    panelGithub: document.getElementById("panel-github"),
    panelInstagram: document.getElementById("panel-instagram"),

    formGithub: document.getElementById("form-github"),
    ghUsername: document.getElementById("gh-username"),
    ghToken: document.getElementById("gh-token"),
    btnToggleToken: document.getElementById("btn-toggle-token"),
    btnTogglePatDrawer: document.getElementById("btn-toggle-pat-drawer"),
    patDrawer: document.getElementById("pat-drawer"),
    btnRunGithub: document.getElementById("btn-run-github"),
    ghCheckpointBanner: document.getElementById("gh-checkpoint-banner"),
    ghCheckpointText: document.getElementById("gh-checkpoint-text"),

    formInstagram: document.getElementById("form-instagram"),
    btnPickZip: document.getElementById("btn-pick-zip"),
    btnPickFolder: document.getElementById("btn-pick-folder"),
    btnRunInstagram: document.getElementById("btn-run-instagram"),
    igSelectedBar: document.getElementById("ig-selected-bar"),
    igSelectedName: document.getElementById("ig-selected-name"),
    btnClearIg: document.getElementById("btn-clear-ig"),
    igAccountLabel: document.getElementById("ig-account-label"),
    igLabelPreview: document.getElementById("ig-label-preview"),
    btnToggleIgGuide: document.getElementById("btn-toggle-ig-guide"),
    igGuideDrawer: document.getElementById("ig-guide-drawer"),
    btnToggleIgLabel: document.getElementById("btn-toggle-ig-label"),
    igLabelDrawer: document.getElementById("ig-label-drawer"),

    progressBox: document.getElementById("progress-box"),
    progressMessage: document.getElementById("progress-message"),
    errorBanner: document.getElementById("error-banner"),
    errorTitle: document.getElementById("error-title"),
    errorText: document.getElementById("error-text"),

    resultsSection: document.getElementById("results-section"),
    resultsTitle: document.getElementById("results-title"),
    resultsSubtitle: document.getElementById("results-subtitle"),
    firstSnapshotBanner: document.getElementById("first-snapshot-banner"),

    kpiFollowing: document.getElementById("kpi-following"),
    kpiFollowers: document.getElementById("kpi-followers"),
    kpiNonFollowers: document.getElementById("kpi-non-followers"),
    kpiNewUnfollowers: document.getElementById("kpi-new-unfollowers"),

    btnCopyUsernames: document.getElementById("btn-copy-usernames"),
    btnExportPdf: document.getElementById("btn-export-pdf"),
    btnExportExcel: document.getElementById("btn-export-excel"),

    searchInput: document.getElementById("search-input"),
    filterTabs: Array.from(document.querySelectorAll(".filter-tab")),
    sortSelect: document.getElementById("sort-select"),
    tableCount: document.getElementById("table-count"),
    resultsTbody: document.getElementById("results-tbody"),
    tableEmptyState: document.getElementById("table-empty-state"),
    emptyStateTitle: document.getElementById("empty-state-title"),
    emptyStateDesc: document.getElementById("empty-state-desc"),
    toastContainer: document.getElementById("toast-container"),
  };

  function getApi() {
    return window.pywebview && window.pywebview.api ? window.pywebview.api : null;
  }

  window.onAnalysisProgress = (message) => {
    if (message && els.progressMessage) {
      els.progressMessage.textContent = String(message);
    }
  };

  // Theme
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    els.iconMoon.classList.toggle("hidden", theme === "dark");
    els.iconSun.classList.toggle("hidden", theme !== "dark");
    try {
      localStorage.setItem("witm-theme", theme);
    } catch (_) {
      // Ignore storage errors
    }
  }

  function initTheme() {
    let saved = "dark";
    try {
      saved = localStorage.getItem("witm-theme") || "dark";
    } catch (_) {
      saved = "dark";
    }
    applyTheme(saved);
  }

  // Drawers
  function toggleDrawer(btn, drawer) {
    const isHidden = drawer.classList.toggle("hidden");
    btn.setAttribute("aria-expanded", String(!isHidden));
  }

  // Toast
  function showToast(message, type = "success", action = null) {
    const toast = document.createElement("div");
    toast.className = "toast";

    const dot = document.createElement("span");
    dot.className = `dot ${type === "error" ? "dot-red" : "dot-neutral"}`;
    toast.appendChild(dot);

    const msgSpan = document.createElement("span");
    msgSpan.className = "toast-msg";
    msgSpan.textContent = message;
    toast.appendChild(msgSpan);

    if (action && action.label && action.onClick) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn-outline btn-sm";
      btn.textContent = action.label;
      btn.addEventListener("click", () => {
        action.onClick();
        toast.remove();
      });
      toast.appendChild(btn);
    }

    els.toastContainer.appendChild(toast);
    setTimeout(() => toast.remove(), 5000);
  }

  // Platform switch
  function setPlatform(platform) {
    state.platform = platform;
    const isGithub = platform === "github";

    els.tabGithub.classList.toggle("active", isGithub);
    els.tabGithub.setAttribute("aria-selected", String(isGithub));
    els.panelGithub.classList.toggle("hidden", !isGithub);

    els.tabInstagram.classList.toggle("active", !isGithub);
    els.tabInstagram.setAttribute("aria-selected", String(!isGithub));
    els.panelInstagram.classList.toggle("hidden", isGithub);

    hideError();

    const platformResult = state.resultsByPlatform[platform] || null;
    if (platformResult) {
      renderResults(platformResult);
    } else {
      state.results = null;
      els.resultsSection.classList.add("hidden");
      els.firstSnapshotBanner.classList.add("hidden");
      els.mainContent.classList.add("is-idle");
      els.btnExportPdf.disabled = true;
      els.btnExportExcel.disabled = true;
    }
  }

  function setBusy(busy, message = "") {
    state.isRunning = busy;
    els.btnRunGithub.disabled = busy;
    els.btnRunInstagram.disabled = busy || !state.instagramPath;
    els.btnPickZip.disabled = busy;
    els.btnPickFolder.disabled = busy;
    els.btnExportPdf.disabled = busy || !state.results;
    els.btnExportExcel.disabled = busy || !state.results;

    if (busy) {
      hideError();
      els.progressMessage.textContent = message || "Checking...";
      els.progressBox.classList.remove("hidden");
    } else {
      els.progressBox.classList.add("hidden");
    }
  }

  function showError(message, title = "Could not complete check") {
    els.errorTitle.textContent = title;
    els.errorText.textContent = message;
    els.errorBanner.classList.remove("hidden");
  }

  function hideError() {
    els.errorBanner.classList.add("hidden");
  }

  // GitHub checkpoint indicator
  let checkpointTimer = null;
  async function refreshGithubCheckpoint() {
    const api = getApi();
    const username = els.ghUsername.value.trim();
    if (!api || !username) {
      els.ghCheckpointBanner.classList.add("hidden");
      return;
    }

    try {
      const res = await api.check_github_checkpoint(username);
      if (res && res.ok && res.has_checkpoint) {
        const parts = Object.entries(res.endpoints || {}).map(
          ([ep, info]) => `${ep}: ${info.cached_count} cached (page ${info.next_page})`
        );
        els.ghCheckpointText.textContent = `Resumable checkpoint saved (${parts.join(", ")}).`;
        els.ghCheckpointBanner.classList.remove("hidden");
      } else {
        els.ghCheckpointBanner.classList.add("hidden");
      }
    } catch (_) {
      els.ghCheckpointBanner.classList.add("hidden");
    }
  }

  // Instagram selection
  function setInstagramSelection(path, name, kind) {
    state.instagramPath = path || "";
    state.instagramKind = kind || "";

    if (state.instagramPath) {
      els.igSelectedName.textContent = name || path;
      els.igSelectedName.title = path;
      els.igSelectedBar.classList.remove("hidden");
      els.btnRunInstagram.disabled = state.isRunning;
    } else {
      els.igSelectedBar.classList.add("hidden");
      els.btnRunInstagram.disabled = true;
    }
  }

  async function pickInstagramSource(kind) {
    const api = getApi();
    if (!api) return;

    const res = kind === "zip"
      ? await api.pick_instagram_zip()
      : await api.pick_instagram_folder();

    if (!res || !res.ok) {
      showError((res && res.error) || "Could not open file picker.");
      return;
    }

    if (!res.cancelled && res.path) {
      hideError();
      setInstagramSelection(res.path, res.name, res.kind || kind);
    }
  }

  // Run analyses
  async function runGithubAnalysis(evt) {
    evt.preventDefault();
    if (state.isRunning) return;

    const api = getApi();
    if (!api) return;

    const username = els.ghUsername.value.trim();
    const token = els.ghToken.value.trim();

    if (!username) {
      showError("Enter a GitHub username to check.");
      els.ghUsername.focus();
      return;
    }

    setBusy(true, `Fetching @${username.replace(/^@/, "")} from GitHub...`);
    try {
      const res = await api.analyze_github(username, token);
      if (!res || !res.ok) {
        let msg = (res && res.error) || "Unexpected error while checking GitHub.";
        if (res && res.checkpoint_saved) {
          msg += " Progress was saved — run again later to resume where it left off.";
        }
        showError(msg, "GitHub check interrupted");
        refreshGithubCheckpoint();
        return;
      }

      els.ghCheckpointBanner.classList.add("hidden");
      renderResults(res);
    } catch (err) {
      showError(String(err), "GitHub check failed");
    } finally {
      setBusy(false);
    }
  }

  async function runInstagramAnalysis(evt) {
    evt.preventDefault();
    if (state.isRunning) return;

    const api = getApi();
    if (!api) return;

    if (!state.instagramPath) {
      showError("Select an Instagram .zip archive or extracted export folder.");
      return;
    }

    const label = els.igAccountLabel.value.trim() || "local_export";
    setBusy(true, "Reading Instagram export...");
    try {
      const res = await api.analyze_instagram(state.instagramPath, label);
      if (!res || !res.ok) {
        showError((res && res.error) || "Could not parse Instagram export.", "Instagram check failed");
        return;
      }

      renderResults(res);
    } catch (err) {
      showError(String(err), "Instagram check failed");
    } finally {
      setBusy(false);
    }
  }

  // Render results
  function renderResults(payload) {
    state.results = payload;
    if (payload && payload.platform) {
      state.resultsByPlatform[payload.platform] = payload;
    }
    state.search = "";
    state.filter = "all";
    state.sort = "index";

    els.mainContent.classList.remove("is-idle");
    els.searchInput.value = "";
    els.sortSelect.value = "index";
    els.filterTabs.forEach((tab) => {
      tab.classList.toggle("active", tab.dataset.filter === "all");
    });

    const isGithub = payload.platform === "github";
    els.resultsTitle.textContent = isGithub
      ? `@${payload.account_id}`
      : payload.account_id === "local_export"
        ? "Instagram export"
        : `Instagram · ${payload.account_id}`;
    els.resultsSubtitle.textContent = payload.stats.generated || payload.stats.last_checked || "";

    els.kpiFollowing.textContent = formatNumber(payload.stats.following);
    els.kpiFollowers.textContent = formatNumber(payload.stats.followers);
    els.kpiNonFollowers.textContent = formatNumber(payload.stats.non_followers);
    els.kpiNewUnfollowers.textContent = formatNumber(payload.stats.new_unfollowers);

    els.kpiNonFollowers.classList.toggle("has-value", Number(payload.stats.non_followers) > 0);
    els.kpiNewUnfollowers.classList.toggle("has-value", Number(payload.stats.new_unfollowers) > 0);

    els.firstSnapshotBanner.classList.toggle("hidden", !payload.is_first_snapshot);
    els.resultsSection.classList.remove("hidden");

    els.btnExportPdf.disabled = false;
    els.btnExportExcel.disabled = false;

    renderTable();
  }

  function formatNumber(val) {
    return typeof val === "number" ? val.toLocaleString() : String(val ?? "0");
  }

  function getFilteredRows() {
    if (!state.results) return [];
    const query = state.search.trim().toLowerCase();

    let rows = state.results.non_followers.filter((row) => {
      if (state.filter === "new" && !row.is_new) return false;
      if (state.filter === "dated" && (!row.unfollow_date || row.unfollow_date.startsWith("Unknown"))) {
        return false;
      }
      if (query && !row.username.toLowerCase().includes(query)) return false;
      return true;
    });

    if (state.sort === "username") {
      rows = [...rows].sort((a, b) => a.username.localeCompare(b.username, undefined, { sensitivity: "base" }));
    } else if (state.sort === "date") {
      rows = [...rows].sort((a, b) => {
        const aKnown = a.unfollow_date && !a.unfollow_date.startsWith("Unknown");
        const bKnown = b.unfollow_date && !b.unfollow_date.startsWith("Unknown");
        if (aKnown && !bKnown) return -1;
        if (!aKnown && bKnown) return 1;
        if (aKnown && bKnown) return b.unfollow_date.localeCompare(a.unfollow_date);
        return a.index - b.index;
      });
    }

    return rows;
  }

  function cleanProfileDisplay(url) {
    return String(url || "").replace(/^https?:\/\/(www\.)?/i, "");
  }

  function renderTable() {
    if (!state.results) return;

    const total = state.results.non_followers.length;
    const rows = getFilteredRows();

    els.tableCount.textContent = rows.length === total ? `${total}` : `${rows.length} / ${total}`;
    els.resultsTbody.innerHTML = "";

    if (rows.length === 0) {
      els.tableEmptyState.classList.remove("hidden");
      if (total === 0) {
        els.emptyStateTitle.textContent = "No non-followers found";
        els.emptyStateDesc.textContent = "Everyone you follow is following you back.";
      } else {
        els.emptyStateTitle.textContent = "No matches";
        els.emptyStateDesc.textContent = "Adjust your search or filter to see results.";
      }
      return;
    }

    els.tableEmptyState.classList.add("hidden");
    const frag = document.createDocumentFragment();

    rows.forEach((row, idx) => {
      const tr = document.createElement("tr");

      const tdIdx = document.createElement("td");
      tdIdx.className = "cell-index";
      tdIdx.textContent = String(idx + 1);
      tr.appendChild(tdIdx);

      const tdUser = document.createElement("td");
      tdUser.className = "cell-username";
      const wrap = document.createElement("span");
      wrap.className = "username-row";
      const nameSpan = document.createElement("span");
      nameSpan.textContent = row.username;
      wrap.appendChild(nameSpan);

      if (row.is_new) {
        const tag = document.createElement("span");
        tag.className = "new-tag";
        const dot = document.createElement("span");
        dot.className = "dot dot-amber";
        tag.appendChild(dot);
        tag.appendChild(document.createTextNode("New"));
        wrap.appendChild(tag);
      }
      tdUser.appendChild(wrap);
      tr.appendChild(tdUser);

      const tdUrl = document.createElement("td");
      if (row.url && /^https?:\/\//i.test(row.url)) {
        const a = document.createElement("a");
        a.href = "#";
        a.className = "profile-link";
        a.appendChild(document.createTextNode(cleanProfileDisplay(row.url)));
        const arrow = document.createElement("span");
        arrow.className = "profile-arrow";
        arrow.textContent = "↗";
        a.appendChild(arrow);
        a.addEventListener("click", (e) => {
          e.preventDefault();
          openExternal(row.url);
        });
        tdUrl.appendChild(a);
      } else {
        tdUrl.textContent = row.url || "—";
      }
      tr.appendChild(tdUrl);

      const tdDate = document.createElement("td");
      tdDate.className = "cell-date";
      const isKnown = row.unfollow_date && !row.unfollow_date.startsWith("Unknown");
      const dateSpan = document.createElement("span");
      dateSpan.className = isKnown ? "date-known" : "date-unknown";
      dateSpan.textContent = isKnown ? row.unfollow_date : "Not in history";
      tdDate.appendChild(dateSpan);
      tr.appendChild(tdDate);

      frag.appendChild(tr);
    });

    els.resultsTbody.appendChild(frag);
  }

  // Exports & helpers
  async function exportReport(fmt) {
    const api = getApi();
    if (!api || !state.results) return;

    try {
      const res = await api.export_report(fmt, state.platform);
      if (!res || !res.ok) {
        showToast((res && res.error) || "Export failed.", "error");
        return;
      }
      if (res.cancelled) return;

      showToast(`Saved ${res.name}`, "success", {
        label: "Open",
        onClick: () => api.open_local_path(res.path),
      });
    } catch (err) {
      showToast(String(err), "error");
    }
  }

  async function copyVisibleUsernames() {
    const rows = getFilteredRows();
    if (rows.length === 0) {
      showToast("Nothing to copy.", "error");
      return;
    }

    const text = rows.map((r) => r.username).join("\n");
    try {
      await navigator.clipboard.writeText(text);
    } catch (_) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    showToast(`Copied ${rows.length} username${rows.length === 1 ? "" : "s"}`);
  }

  async function openExternal(url) {
    const api = getApi();
    if (api) {
      await api.open_external_url(url);
    } else {
      window.open(url, "_blank", "noopener,noreferrer");
    }
  }

  async function loadAppInfo() {
    const api = getApi();
    if (!api) return;

    try {
      const info = await api.get_app_info();
      if (info && info.ok && info.version) {
        els.appVersion.textContent = `v${info.version}`;
      }
    } catch (_) {
      // Non-critical
    }
  }

  function bindEvents() {
    els.tabGithub.addEventListener("click", () => setPlatform("github"));
    els.tabInstagram.addEventListener("click", () => setPlatform("instagram"));

    els.btnTheme.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      applyTheme(current === "dark" ? "light" : "dark");
    });

    els.btnSnapshots.addEventListener("click", async () => {
      const api = getApi();
      if (!api) return;
      const res = await api.open_snapshots_folder();
      if (res && !res.ok) {
        showToast(res.error || "Could not open snapshots folder.", "error");
      }
    });

    els.btnTogglePatDrawer.addEventListener("click", () => toggleDrawer(els.btnTogglePatDrawer, els.patDrawer));
    els.btnToggleIgGuide.addEventListener("click", () => toggleDrawer(els.btnToggleIgGuide, els.igGuideDrawer));
    els.btnToggleIgLabel.addEventListener("click", () => toggleDrawer(els.btnToggleIgLabel, els.igLabelDrawer));

    els.igAccountLabel.addEventListener("input", () => {
      const val = els.igAccountLabel.value.trim();
      els.igLabelPreview.textContent = val || "default";
    });

    els.btnToggleToken.addEventListener("click", () => {
      const hidden = els.ghToken.type === "password";
      els.ghToken.type = hidden ? "text" : "password";
      els.btnToggleToken.textContent = hidden ? "Hide" : "Show";
    });

    els.ghUsername.addEventListener("input", () => {
      clearTimeout(checkpointTimer);
      checkpointTimer = setTimeout(refreshGithubCheckpoint, 350);
    });

    els.formGithub.addEventListener("submit", runGithubAnalysis);
    els.formInstagram.addEventListener("submit", runInstagramAnalysis);

    els.btnPickZip.addEventListener("click", () => pickInstagramSource("zip"));
    els.btnPickFolder.addEventListener("click", () => pickInstagramSource("folder"));
    els.btnClearIg.addEventListener("click", () => setInstagramSelection("", "", ""));

    els.btnExportPdf.addEventListener("click", () => exportReport("pdf"));
    els.btnExportExcel.addEventListener("click", () => exportReport("excel"));
    els.btnCopyUsernames.addEventListener("click", copyVisibleUsernames);

    els.searchInput.addEventListener("input", (e) => {
      state.search = e.target.value;
      renderTable();
    });

    els.filterTabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        state.filter = tab.dataset.filter || "all";
        els.filterTabs.forEach((t) => t.classList.toggle("active", t === tab));
        renderTable();
      });
    });

    els.sortSelect.addEventListener("change", (e) => {
      state.sort = e.target.value;
      renderTable();
    });

    document.querySelectorAll(".external-link[data-url]").forEach((link) => {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        const url = link.getAttribute("data-url");
        if (url) openExternal(url);
      });
    });
  }

  initTheme();
  bindEvents();

  if (getApi()) {
    loadAppInfo();
  } else {
    window.addEventListener("pywebviewready", loadAppInfo);
  }
})();