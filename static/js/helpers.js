/* CodePilot Nexus - shared rendering helpers */
function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

const Toast = {
  show(message, type) {
    const container = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = `toast toast-${type || "info"}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => el.remove(), 8000);
  },
  success(msg) { this.show(msg, "success"); },
  error(msg) { this.show(msg, "error"); },
  warning(msg) { this.show(msg, "warning"); },
  info(msg) { this.show(msg, "info"); },
};

function renderList(items, emptyLabel) {
  if (!items || items.length === 0) {
    return `<ul class="result-list empty-list"><li>${escapeHtml(emptyLabel || "None found.")}</li></ul>`;
  }
  return `<ul class="result-list">${items.map((i) => `<li>${escapeHtml(i)}</li>`).join("")}</ul>`;
}

function renderSection(title, contentHtml) {
  if (!contentHtml) return "";
  return `<div class="result-section"><h3>${escapeHtml(title)}</h3>${contentHtml}</div>`;
}

function renderParagraph(text) {
  if (!text) return "";
  return `<p>${escapeHtml(text)}</p>`;
}

let _codeBlockCounter = 0;
function renderCodeBlock(code, language) {
  if (!code) return "";
  _codeBlockCounter += 1;
  const id = `code-block-${_codeBlockCounter}`;
  const lang = (language || "plaintext").toLowerCase();
  return `
    <div class="code-block-wrap">
      <button class="btn btn-ghost btn-sm copy-btn" data-copy-target="${id}">📋 Copy</button>
      <pre class="code-block"><code id="${id}" class="language-${escapeHtml(lang)}">${escapeHtml(code)}</code></pre>
    </div>`;
}

function highlightAll() {
  if (window.hljs) {
    document.querySelectorAll("pre.code-block code").forEach((block) => {
      try { window.hljs.highlightElement(block); } catch (e) { /* ignore highlight failures */ }
    });
  }
}

function wireCopyButtons(container) {
  container.querySelectorAll(".copy-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (!target) return;
      navigator.clipboard.writeText(target.textContent).then(() => {
        Toast.success("Copied to clipboard.");
      }).catch(() => Toast.error("Could not copy to clipboard."));
    });
  });
}

function severityClass(sev) {
  const s = (sev || "").toLowerCase();
  return `sev-${s}`;
}

function impactClass(impact) {
  const i = (impact || "").toLowerCase();
  return `impact-${i}`;
}

function renderMeta(meta) {
  if (!meta) return "";
  const badge = `<span class="provider-badge">● ${escapeHtml(meta.provider_label || meta.provider || "AI")}</span>`;
  const fallback = meta.fallback_used ? `<span class="fallback-note">${escapeHtml(meta.status_message)}</span>` : `<span class="fallback-note" style="color:var(--text-faint)">${escapeHtml(meta.status_message)}</span>`;
  return badge + fallback;
}
