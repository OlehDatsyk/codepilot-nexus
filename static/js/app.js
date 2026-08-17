/* CodePilot Nexus - main application wiring */
(function () {
  let currentFeature = "chat";

  const el = {
    languageSelect: document.getElementById("language-select"),
    targetLanguageSelect: document.getElementById("target-language-select"),
    targetLanguageRow: document.getElementById("target-language-row"),
    docTypeRow: document.getElementById("doc-type-row"),
    docTypeSelect: document.getElementById("doc-type-select"),
    messageField: document.getElementById("message-field"),
    messageInput: document.getElementById("message-input"),
    promptField: document.getElementById("prompt-field"),
    promptInput: document.getElementById("prompt-input"),
    codeField: document.getElementById("code-field"),
    codeInput: document.getElementById("code-input"),
    codeBField: document.getElementById("code-b-field"),
    codeBInput: document.getElementById("code-b-input"),
    debugFields: document.getElementById("debug-fields"),
    errorInput: document.getElementById("error-input"),
    tracebackInput: document.getElementById("traceback-input"),
    goalField: document.getElementById("goal-field"),
    goalSelect: document.getElementById("goal-select"),
    featureTitle: document.getElementById("feature-title"),
    featureDesc: document.getElementById("feature-desc"),
    runBtn: document.getElementById("run-btn"),
    charCount: document.getElementById("char-count"),
    resultBody: document.getElementById("result-body"),
    resultMeta: document.getElementById("result-meta"),
    providerSelect: document.getElementById("provider-select"),
    fileInput: document.getElementById("file-input"),
    statusDot: document.getElementById("status-dot"),
    statusText: document.getElementById("status-text"),
    themeToggle: document.getElementById("theme-toggle"),
    providersLink: document.getElementById("providers-link"),
    providersModal: document.getElementById("providers-modal"),
    providersModalBody: document.getElementById("providers-modal-body"),
    providersModalClose: document.getElementById("providers-modal-close"),
  };

  // --- Populate language dropdowns -----------------------------------
  function fillLanguages(select, defaultValue) {
    select.innerHTML = LANGUAGES.map(([value, label]) => `<option value="${value}">${label}</option>`).join("");
    if (defaultValue) select.value = defaultValue;
  }
  fillLanguages(el.languageSelect, "python");
  fillLanguages(el.targetLanguageSelect, "javascript");

  // --- Theme -----------------------------------------------------------
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    el.themeToggle.textContent = theme === "dark" ? "🌙" : "☀️";
  }
  let savedTheme = "dark";
  try { savedTheme = localStorage.getItem("codepilot-theme") || "dark"; } catch (e) { /* storage unavailable */ }
  applyTheme(savedTheme);
  el.themeToggle.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    applyTheme(next);
    try { localStorage.setItem("codepilot-theme", next); } catch (e) { /* ignore */ }
  });

  // --- Feature switching -------------------------------------------------
  function setVisible(elm, visible) { elm.style.display = visible ? "" : "none"; }

  function switchFeature(featureId) {
    currentFeature = featureId;
    const feature = FEATURES[featureId];
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.feature === featureId);
    });
    el.featureTitle.textContent = feature.title;
    el.featureDesc.textContent = feature.desc;

    setVisible(el.messageField, !!feature.fields.message);
    setVisible(el.promptField, !!feature.fields.prompt);
    setVisible(el.codeField, !!feature.fields.code || !!feature.fields.codeOptional);
    if (el.codeField.style.display !== "none") {
      el.codeInput.placeholder = feature.fields.codeOptional
        ? "Paste relevant code here (optional)..."
        : "Paste your code here...";
    }
    setVisible(el.codeBField, !!feature.fields.codeB);
    setVisible(el.debugFields, !!feature.fields.debugFields);
    setVisible(el.goalField, !!feature.fields.goal);
    setVisible(el.targetLanguageRow, !!feature.fields.targetLanguage);
    setVisible(el.docTypeRow, !!feature.fields.docType);

    el.runBtn.textContent = feature.title === "Ask AI" ? "Ask AI" : `Run ${feature.title}`;
    updateCharCount();
  }

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchFeature(btn.dataset.feature));
  });
  switchFeature("chat");

  // --- Character count / soft length guard -------------------------------
  function updateCharCount() {
    const len = (el.codeInput.value || "").length;
    el.charCount.textContent = len > 0 ? `${len.toLocaleString()} characters` : "";
  }
  el.codeInput.addEventListener("input", updateCharCount);

  // --- File upload ---------------------------------------------------------
  el.fileInput.addEventListener("change", async () => {
    const file = el.fileInput.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      const uploaded = await Api.postForm("/api/upload", formData);
      el.codeInput.value = uploaded.content;
      if (LANGUAGES.some(([value]) => value === uploaded.language)) {
        el.languageSelect.value = uploaded.language;
      }
      updateCharCount();
      Toast.success(`Loaded ${uploaded.filename} (${uploaded.language}). Nothing was executed - this file was only read as text.`);
    } catch (e) {
      Toast.error("Upload failed: " + e.message);
    } finally {
      el.fileInput.value = "";
    }
  });

  // --- Run ------------------------------------------------------------------
  function buildContext() {
    return {
      language: el.languageSelect.value,
      targetLanguage: el.targetLanguageSelect.value,
      docType: el.docTypeSelect.value,
      message: el.messageInput.value,
      prompt: el.promptInput.value,
      code: el.codeInput.value,
      codeB: el.codeBInput.value,
      errorMessage: el.errorInput.value,
      traceback: el.tracebackInput.value,
      goal: el.goalSelect.value,
      provider: el.providerSelect.value,
    };
  }

  function renderError(message) {
    el.resultMeta.innerHTML = "";
    el.resultBody.innerHTML = `<div class="error-state">⚠ ${escapeHtml(message)}</div>`;
  }

  el.runBtn.addEventListener("click", async () => {
    const feature = FEATURES[currentFeature];
    let requestBody;
    try {
      requestBody = feature.buildRequest(buildContext());
    } catch (validationError) {
      Toast.warning(validationError.message);
      return;
    }

    el.runBtn.disabled = true;
    const originalLabel = el.runBtn.textContent;
    el.runBtn.textContent = "Working...";
    el.resultBody.innerHTML = `<div class="loading">Contacting the AI provider...</div>`;
    el.resultMeta.innerHTML = "";

    try {
      const response = await Api.post(feature.endpoint, requestBody);
      el.resultMeta.innerHTML = renderMeta(response.meta);
      el.resultBody.innerHTML = feature.render(response.result);
      wireCopyButtons(el.resultBody);
      highlightAll();
    } catch (e) {
      renderError(e.message);
    } finally {
      el.runBtn.disabled = false;
      el.runBtn.textContent = originalLabel;
    }
  });

  // --- Provider status ---------------------------------------------------
  async function refreshStatus() {
    try {
      const health = await Api.get("/api/health");
      const providers = await Api.get("/api/providers");
      const configuredCount = providers.configured.length;
      if (configuredCount === 0) {
        el.statusDot.className = "status-dot error";
        el.statusText.textContent = "No AI provider configured";
      } else {
        el.statusDot.className = "status-dot ready";
        el.statusText.textContent = `AI Ready (${configuredCount} provider${configuredCount > 1 ? "s" : ""})`;
      }
    } catch (e) {
      el.statusDot.className = "status-dot error";
      el.statusText.textContent = "Server unreachable";
    }
  }
  refreshStatus();

  // --- Providers modal -----------------------------------------------------
  async function openProvidersModal() {
    el.providersModal.classList.remove("hidden");
    el.providersModalBody.innerHTML = `<div class="loading">Loading...</div>`;
    try {
      const providers = await Api.get("/api/providers");
      el.providersModalBody.innerHTML = Object.entries(providers.providers).map(([key, info]) => `
        <div class="provider-row">
          <span>${escapeHtml(info.label)} <span style="color:var(--text-faint)">(${escapeHtml(info.model)})</span></span>
          <span class="severity-badge ${info.configured ? "sev-none" : "sev-medium"}">${info.configured ? "Available" : "Not configured"}</span>
        </div>`).join("");
    } catch (e) {
      el.providersModalBody.innerHTML = `<div class="error-state">Failed to load provider status: ${escapeHtml(e.message)}</div>`;
    }
  }
  el.providersLink.addEventListener("click", (evt) => { evt.preventDefault(); openProvidersModal(); });
  el.providersModalClose.addEventListener("click", () => el.providersModal.classList.add("hidden"));
  el.providersModal.addEventListener("click", (evt) => {
    if (evt.target === el.providersModal) el.providersModal.classList.add("hidden");
  });
})();
