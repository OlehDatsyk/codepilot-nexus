/* CodePilot Nexus - per-feature configuration: fields shown, request
   building, and result rendering. Keeping this table-driven means app.js
   doesn't need a giant if/else chain for every feature. */

const LANGUAGES = [
  ["python", "Python"], ["javascript", "JavaScript"], ["typescript", "TypeScript"],
  ["java", "Java"], ["csharp", "C#"], ["cpp", "C++"], ["c", "C"], ["go", "Go"],
  ["rust", "Rust"], ["php", "PHP"], ["ruby", "Ruby"], ["sql", "SQL"],
  ["html", "HTML"], ["css", "CSS"], ["json", "JSON"], ["yaml", "YAML"],
  ["markdown", "Markdown"], ["bash", "Bash"], ["other", "Other"],
];

function requireNonEmpty(value, label) {
  if (!value || !value.trim()) throw new Error(`${label} is required.`);
  return value;
}

const FEATURES = {
  chat: {
    title: "Ask AI",
    desc: "Ask a free-form question about programming, or about the code below.",
    endpoint: "/api/chat",
    fields: { language: true, message: true, code: true, codeOptional: true },
    buildRequest(ctx) {
      return {
        message: requireNonEmpty(ctx.message, "Message"),
        code: ctx.code,
        language: ctx.language,
        provider: ctx.provider,
      };
    },
    render(r) {
      return renderSection("Reply", `<p>${escapeHtml(r.reply)}</p>`);
    },
  },

  explain: {
    title: "Explain Code",
    desc: "Get a beginner-friendly and a technical explanation of what your code does.",
    endpoint: "/api/explain",
    fields: { language: true, code: true },
    buildRequest(ctx) {
      return { code: requireNonEmpty(ctx.code, "Code"), language: ctx.language, provider: ctx.provider };
    },
    render(r) {
      return [
        renderSection("Summary", renderParagraph(r.summary)),
        renderSection("Beginner-Friendly Explanation", renderParagraph(r.beginner_explanation)),
        renderSection("Technical Explanation", renderParagraph(r.technical_explanation)),
        renderSection("Key Functions", renderList(r.key_functions)),
        renderSection("Key Variables", renderList(r.key_variables)),
        renderSection("Classes", renderList(r.classes)),
        renderSection("Control Flow", renderParagraph(r.control_flow)),
        renderSection("Dependencies", renderList(r.dependencies)),
        renderSection("Potential Problems", renderList(r.potential_problems, "No obvious problems found.")),
      ].join("");
    },
  },

  debug: {
    title: "Debug Code",
    desc: "Provide code and, optionally, an error message or traceback. The AI will identify the cause and suggest a fix.",
    endpoint: "/api/debug",
    fields: { language: true, code: true, debugFields: true },
    buildRequest(ctx) {
      return {
        code: requireNonEmpty(ctx.code, "Code"),
        language: ctx.language,
        error_message: ctx.errorMessage || "",
        traceback: ctx.traceback || "",
        provider: ctx.provider,
      };
    },
    render(r) {
      return [
        renderSection("Likely Cause", renderParagraph(r.likely_cause)),
        renderSection("Explanation", renderParagraph(r.explanation)),
        renderSection("Corrected Code", renderCodeBlock(r.corrected_code, "")),
        renderSection("Fix Explanation", renderParagraph(r.fix_explanation)),
        renderSection("Additional Notes", renderParagraph(r.additional_notes)),
      ].join("");
    },
  },

  review: {
    title: "Code Review",
    desc: "A structured review covering correctness, readability, maintainability, architecture, and more.",
    endpoint: "/api/review",
    fields: { language: true, code: true },
    buildRequest(ctx) {
      return { code: requireNonEmpty(ctx.code, "Code"), language: ctx.language, provider: ctx.provider };
    },
    render(r) {
      const rating = `<div class="rating-badge">⭐ Rating: ${r.rating}/10</div>`;
      return [
        rating,
        renderSection("Overall Summary", renderParagraph(r.overall_summary)),
        renderSection("Correctness", renderParagraph(r.correctness)),
        renderSection("Readability", renderParagraph(r.readability)),
        renderSection("Maintainability", renderParagraph(r.maintainability)),
        renderSection("Architecture", renderParagraph(r.architecture)),
        renderSection("Code Smells", renderList(r.code_smells, "None found.")),
        renderSection("Duplicated Code", renderList(r.duplicated_code, "None found.")),
        renderSection("Unnecessary Complexity", renderList(r.unnecessary_complexity, "None found.")),
        renderSection("Error Handling", renderParagraph(r.error_handling)),
        renderSection("Security Notes", renderParagraph(r.security_notes)),
        renderSection("Performance Notes", renderParagraph(r.performance_notes)),
      ].join("");
    },
  },

  refactor: {
    title: "Refactor Code",
    desc: "Choose a goal and get a before/after comparison with an explanation of every change.",
    endpoint: "/api/refactor",
    fields: { language: true, code: true, goal: true },
    buildRequest(ctx) {
      return {
        code: requireNonEmpty(ctx.code, "Code"),
        language: ctx.language,
        goal: ctx.goal,
        provider: ctx.provider,
      };
    },
    render(r) {
      const pair = `
        <div class="code-pair">
          <div class="code-pair-col"><h4>Before</h4>${renderCodeBlock(r.before_code, "")}</div>
          <div class="code-pair-col"><h4>After</h4>${renderCodeBlock(r.after_code, "")}</div>
        </div>`;
      return [
        renderSection("Before / After", pair),
        renderSection("Explanation", renderParagraph(r.explanation)),
        renderSection("Improvements", renderList(r.improvements)),
      ].join("");
    },
  },

  generate: {
    title: "Generate Code",
    desc: "Describe what you want to build in plain English and get usable, working code.",
    endpoint: "/api/generate",
    fields: { language: true, prompt: true },
    buildRequest(ctx) {
      return { prompt: requireNonEmpty(ctx.prompt, "Description"), language: ctx.language, provider: ctx.provider };
    },
    render(r) {
      return [
        renderSection("Generated Code", renderCodeBlock(r.code, "")),
        renderSection("Explanation", renderParagraph(r.explanation)),
      ].join("");
    },
  },

  tests: {
    title: "Generate Tests",
    desc: "Generate a test suite using an appropriate framework for the selected language.",
    endpoint: "/api/tests",
    fields: { language: true, code: true },
    buildRequest(ctx) {
      return { code: requireNonEmpty(ctx.code, "Code"), language: ctx.language, provider: ctx.provider };
    },
    render(r) {
      return [
        renderSection("Framework", renderParagraph(r.framework)),
        renderSection("Test Code", renderCodeBlock(r.test_code, "")),
        renderSection("Explanation", renderParagraph(r.explanation)),
      ].join("");
    },
  },

  security: {
    title: "Security Scan",
    desc: "Static analysis for common security issues. Code is never executed.",
    endpoint: "/api/security",
    fields: { language: true, code: true },
    buildRequest(ctx) {
      return { code: requireNonEmpty(ctx.code, "Code"), language: ctx.language, provider: ctx.provider };
    },
    render(r) {
      const riskBadge = `<span class="severity-badge ${severityClass(r.overall_risk)}">Overall risk: ${escapeHtml(r.overall_risk)}</span>`;
      const issuesHtml = (r.issues && r.issues.length)
        ? r.issues.map((issue) => `
            <div class="issue-card">
              <div class="issue-card-top">
                <span class="severity-badge ${severityClass(issue.severity)}">${escapeHtml(issue.severity)}</span>
                <b>${escapeHtml(issue.title)}</b>
              </div>
              ${issue.location ? `<div class="location">${escapeHtml(issue.location)}</div>` : ""}
              <p>${escapeHtml(issue.description)}</p>
              <p><b>Recommendation:</b> ${escapeHtml(issue.recommendation)}</p>
            </div>`).join("")
        : `<div class="result-list empty-list">No security issues found.</div>`;
      return [
        renderSection("Overall Risk", riskBadge),
        renderSection("Summary", renderParagraph(r.summary)),
        renderSection("Issues", issuesHtml),
      ].join("");
    },
  },

  performance: {
    title: "Performance Analysis",
    desc: "Identify inefficient algorithms, unnecessary loops, and other performance problems.",
    endpoint: "/api/performance",
    fields: { language: true, code: true },
    buildRequest(ctx) {
      return { code: requireNonEmpty(ctx.code, "Code"), language: ctx.language, provider: ctx.provider };
    },
    render(r) {
      const issuesHtml = (r.issues && r.issues.length)
        ? r.issues.map((issue) => `
            <div class="issue-card">
              <div class="issue-card-top">
                <span class="impact-badge ${impactClass(issue.impact)}">${escapeHtml(issue.impact)} impact</span>
                <b>${escapeHtml(issue.title)}</b>
              </div>
              ${issue.location ? `<div class="location">${escapeHtml(issue.location)}</div>` : ""}
              <p>${escapeHtml(issue.description)}</p>
              <p><b>Suggestion:</b> ${escapeHtml(issue.suggestion)}</p>
            </div>`).join("")
        : `<div class="result-list empty-list">No performance issues found.</div>`;
      return [
        renderSection("Summary", renderParagraph(r.summary)),
        renderSection("Issues", issuesHtml),
      ].join("");
    },
  },

  translate: {
    title: "Translate Code",
    desc: "Convert code from one programming language to another.",
    endpoint: "/api/translate",
    fields: { language: true, targetLanguage: true, code: true },
    buildRequest(ctx) {
      return {
        code: requireNonEmpty(ctx.code, "Code"),
        source_language: ctx.language,
        target_language: ctx.targetLanguage,
        provider: ctx.provider,
      };
    },
    render(r) {
      return [
        renderSection("Translated Code", renderCodeBlock(r.translated_code, "")),
        renderSection("Notes", renderParagraph(r.notes)),
      ].join("");
    },
  },

  documentation: {
    title: "Documentation Generator",
    desc: "Generate docstrings/comments, a README section, or API documentation for your code.",
    endpoint: "/api/documentation",
    fields: { language: true, code: true, docType: true },
    buildRequest(ctx) {
      return {
        code: requireNonEmpty(ctx.code, "Code"),
        language: ctx.language,
        doc_type: ctx.docType,
        provider: ctx.provider,
      };
    },
    render(r) {
      return [
        renderSection("Documented Code", renderCodeBlock(r.documented_code, "")),
        renderSection("README Section", r.readme_section ? renderCodeBlock(r.readme_section, "markdown") : ""),
        renderSection("Summary", renderParagraph(r.summary)),
      ].join("");
    },
  },

  compare: {
    title: "Compare Code",
    desc: "Compare two pieces of code for differences, advantages, performance, and security.",
    endpoint: "/api/compare",
    fields: { language: true, code: true, codeB: true },
    buildRequest(ctx) {
      return {
        code_a: requireNonEmpty(ctx.code, "Code A"),
        code_b: requireNonEmpty(ctx.codeB, "Code B"),
        language: ctx.language,
        provider: ctx.provider,
      };
    },
    render(r) {
      return [
        renderSection("Differences", renderList(r.differences)),
        renderSection("Advantages of Code A", renderList(r.advantages_a)),
        renderSection("Advantages of Code B", renderList(r.advantages_b)),
        renderSection("Performance Comparison", renderParagraph(r.performance_comparison)),
        renderSection("Readability Comparison", renderParagraph(r.readability_comparison)),
        renderSection("Maintainability Comparison", renderParagraph(r.maintainability_comparison)),
        renderSection("Security Comparison", renderParagraph(r.security_comparison)),
        renderSection("Recommendation", renderParagraph(r.recommendation)),
      ].join("");
    },
  },
};
