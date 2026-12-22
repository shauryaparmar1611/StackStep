const data = document.querySelector("#practice-data");
if (data) {
  const { event, mode, topics, drilling } = JSON.parse(data.textContent);
  const key = "stackstep.practice.v1";
  const status = document.querySelector("#storage-status");
  const notes = document.querySelector("#record-notes");
  const preference = key + ".notes";
  const pending = key + ".pending";
  const code = document.querySelector("#learner-code");
  const codeKey = key + ".code";
  let history = [];
  try {
    history = JSON.parse(sessionStorage.getItem(key) || "[]");
    notes.checked = sessionStorage.getItem(preference) === "yes";
    code.value = sessionStorage.getItem(codeKey) || "";
    const submitted = JSON.parse(sessionStorage.getItem(pending) || "null");
    sessionStorage.removeItem(pending);
    if (!Array.isArray(history)) history = [];
    if (event && !history.some(item => item.id === event.id)) {
      const entry = { ...event, time: new Date().toISOString() };
      if (notes.checked && submitted && submitted.cursor === event.cursor) {
        entry.prediction = submitted.prediction;
        entry.operators = submitted.operators;
        if (event.action === "hint") entry.note = submitted.note;
      }
      history.push(entry);
      sessionStorage.setItem(key, JSON.stringify(history));
    }
  } catch {
    status.textContent = "Tab storage is unavailable. This report may be incomplete.";
    notes.disabled = true;
  }
  // Keep raw answers in this tab across the redirect that follows a correct check.
  document.querySelector("#answer")?.addEventListener("submit", e => {
    if (!notes.checked || e.defaultPrevented) return;
    const fields = e.currentTarget.elements;
    try {
      sessionStorage.setItem(pending, JSON.stringify({
        cursor: fields.cursor.value, prediction: fields.prediction.value,
        operators: fields.operators?.value, note: fields.reasoning?.value,
      }));
    } catch {
      status.textContent = "Tab storage is full. The answer may be missing from your report.";
    }
  });
  notes.onchange = () => sessionStorage.setItem(preference, notes.checked ? "yes" : "no");
  code.oninput = () => {
    if (code.validity.valid) sessionStorage.setItem(codeKey, code.value.toUpperCase());
  };

  function csvCell(value) {
    let text = String(value ?? "");
    // Keep expressions and free text literal when opened in a spreadsheet.
    if (/^\s*[=+@-]/.test(text) && !/^-?\d+$/.test(text)) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  }
  function download(csv) {
    if (!code.reportValidity()) return;
    const tester = code.value.toUpperCase();
    const records = history.map(({note, prediction, operators, ...entry}) =>
      notes.checked ? {...entry, note, prediction, operators} : entry);
    const columns = ["time", "mode", "expression", "practice", "step", "token", "action",
      "prediction", "operators", "correct", "first", "hints_before", "hinted_this_step",
      "observation", "note", "hint", "text", "source", "reason", "suggestion", "inferred",
      "target", "focus", "independent", "completed", "score", "possible"];
    const contents = csv ? "\uFEFF" + [
      ["tester", ...columns].join(","),
      ...records.map(row => [tester, ...columns.map(key => row[key])].map(csvCell).join(",")),
    ].join("\r\n") : JSON.stringify({version: 2, tester, records}, null, 2);
    const blob = new Blob([contents], {type: csv ? "text/csv;charset=utf-8" : "application/json"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "StackStep-session" + (tester ? "-" + tester : "") + (csv ? ".csv" : ".json");
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  document.querySelector("#download-report").onclick = () => download(false);
  document.querySelector("#download-csv").onclick = () => download(true);

  const events = history.filter(item => item.mode === mode);
  const checks = events.filter(item => item.action === "check");
  const misses = checks.filter(item => !item.correct);
  const hints = events.filter(item => item.action === "hint");
  const finished = checks.filter(item => item.completed);
  const first = checks.filter(item => item.first);
  const accuracy = first.length ? Math.round(100 * first.filter(item => item.correct).length / first.length) : null;
  const targets = checks.filter(item => item.focus && item.correct);
  const independent = targets.filter(item => item.independent);
  if (hints.length) {
    const categories = new Map();
    for (const hint of hints) {
      const label = hint.reason === "unclear" ? "Clarification" : topics[hint.suggestion] || "General guidance";
      categories.set(label, (categories.get(label) || 0) + 1);
    }
    document.querySelector("#hint-summary").textContent = "Hints by topic · " +
      [...categories].map(([label, total]) => label + " × " + total).join(" · ");
  }
  const count = (n, noun) => `${n} ${noun}${n === 1 ? "" : "s"}`;
  for (const [value, label] of [
    [accuracy === null ? "—" : accuracy + "%", "First try"],
    [finished.length, "Finished"], [checks.length, "Attempts"],
    [misses.length, "Incorrect"], [hints.length, "Hints"],
  ]) {
    const cell = document.createElement("div");
    const number = document.createElement("strong");
    number.textContent = value;
    cell.append(number, label);
    document.querySelector("#totals").append(cell);
  }
  if (targets.length) {
    document.querySelector("#progress-note").textContent =
      `${independent.length} of ${targets.length} target steps solved first try without a hint.`;
  }

  const ranked = Object.keys(topics).map(topic => ({
    topic,
    errors: misses.filter(item => item.suggestion === topic).length,
    inferred: hints.filter(item => item.inferred && item.suggestion === topic).length,
  })).filter(item => item.errors + item.inferred > 0)
    .sort((a, b) => (b.errors + b.inferred) - (a.errors + a.inferred) || b.inferred - a.inferred);
  for (const row of ranked) {
    const line = document.createElement("p");
    line.textContent = `${topics[row.topic]} · ${count(row.errors, "incorrect attempt")} · ${count(row.inferred, "AI suggestion")}`;
    document.querySelector("#topics").append(line);
  }
  if (ranked.length && !drilling) {
    const form = document.querySelector("#drill-form");
    const best = ranked[0].topic;
    form.hidden = false;
    form.elements.topic.value = best;
    form.querySelector("button").textContent = `Practise ${topics[best].toLowerCase()} · 3 problems`;
  }
  document.querySelector("#clear-report").onclick = () => {
    if (!confirm("Clear the report for all four modes in this tab?")) return;
    sessionStorage.removeItem(key);
    sessionStorage.removeItem(preference);
    sessionStorage.removeItem(pending);
    sessionStorage.removeItem(codeKey);
    location.replace(location.pathname);
  };
}
