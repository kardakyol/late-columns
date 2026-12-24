// user interface, the calculations run in worker.js

const worker = new Worker("worker.js", { type: "module" });
const files = { old: null, new: null };
let columns = [];
let lastStep = Promise.resolve();

const TITLES = {
  with_outcome: ["Changed with the outcome", "Late columns, do not train on the new values."],
  until_outcome: ["Changed until the outcome", "Late columns, use the value of the decision date."],
  always: ["Changed in all groups", "The change is not caused by the outcome."],
};
const MIN_AUC = 0.4;   // left end of the scale

const get = (id) => document.getElementById(id);

// run one step in the worker
// a step waits for the step before it, otherwise it would receive the answer of that step
function runStep(step, message = {}) {
  const send = () => new Promise((resolve, reject) => {
    worker.onmessage = (event) => {
      if (event.data.error) reject(new Error(event.data.error));
      else resolve(event.data.result);
    };
    worker.postMessage({ step, ...message });
  });
  lastStep = lastStep.then(send, send);
  return lastStep;
}

function showStatus(text, isError = false) {
  get("status").textContent = text;
  get("status").classList.toggle("error", isError);
}

function createElement(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

// ---------- files ----------

// file name inside the worker
function getPath(side) {
  return side + (files[side].name.toLowerCase().endsWith(".parquet") ? ".parquet" : ".csv");
}

async function selectFile(side, file) {
  if (!/\.(csv|parquet)$/i.test(file.name)) {
    showStatus(`${file.name} is not a .csv or .parquet file`, true);
    return;
  }
  files[side] = file;
  const box = get(side + "-file");
  box.classList.add("ready");
  box.querySelector(".selected").textContent = file.name;
  if (files.old && files.new) await inspectFiles();
}

async function inspectFiles() {
  const [oldFile, newFile] = [files.old, files.new];
  const isSelected = () => files.old === oldFile && files.new === newFile;
  get("settings").hidden = true;
  get("result").hidden = true;
  showStatus("Loading Python, about 30 MB on the first visit");
  try {
    columns = await runStep("inspect", {
      oldName: getPath("old"), oldBytes: new Uint8Array(await oldFile.arrayBuffer()),
      newName: getPath("new"), newBytes: new Uint8Array(await newFile.arrayBuffer()),
    });
  } catch (error) {
    if (isSelected()) showStatus(error.message, true);
    return;
  }

  // another file was selected in the meantime, its own inspection shows the settings
  if (!isSelected()) return;
  if (columns.length === 0) {
    showStatus("The two files have no shared columns", true);
    return;
  }
  showStatus("");
  showSettings();
}

for (const side of ["old", "new"]) {
  const box = get(side + "-file");
  box.querySelector("input").addEventListener("change", (event) => {
    if (event.target.files.length > 0) selectFile(side, event.target.files[0]);
  });
  box.addEventListener("dragover", (event) => { event.preventDefault(); box.classList.add("over"); });
  box.addEventListener("dragleave", () => box.classList.remove("over"));
  box.addEventListener("drop", (event) => {
    event.preventDefault();
    box.classList.remove("over");
    if (event.dataTransfer.files.length > 0) selectFile(side, event.dataTransfer.files[0]);
  });
}

get("example").addEventListener("click", async () => {
  for (const [side, name] of [["old", "loans_june_2025.csv"], ["new", "loans_june_2026.csv"]]) {
    const response = await fetch("example/" + name);
    await selectFile(side, new File([await response.blob()], name));
  }
});

// ---------- settings ----------

function showChoices(id, names, isSelected) {
  get(id).replaceChildren();
  for (const name of names) {
    const label = createElement("label");
    const input = createElement("input");
    input.type = "checkbox";
    input.value = name;
    input.checked = isSelected(name);
    label.append(input, createElement("span", name));
    get(id).append(label);
  }
}

function getSelected(id) {
  return [...get(id).querySelectorAll("input:checked")].map((input) => input.value);
}

// key and outcome are preselected by their values and names
function showSettings() {
  const key = columns.find((column) => column.is_key);
  showChoices("key", columns.map((column) => column.name), (name) => key !== undefined && name === key.name);

  const candidates = columns.filter((column) => column.values.length > 1);
  get("outcome").replaceChildren(...candidates.map((column) => new Option(column.name)));
  const guess = candidates.find((column) => /status|outcome|result|disp/i.test(column.name));
  if (guess) get("outcome").value = guess.name;
  showOutcomes();
  get("settings").hidden = false;
}

function showOutcomes() {
  const outcome = columns.find((column) => column.name === get("outcome").value);
  const values = outcome ? outcome.values.map(([value]) => value) : [];
  const isBad = (value) => /fail|charg|chgoff|default|lost|false|bad/i.test(value);
  const isGood = (value) => !isBad(value) && /paid|pif|success|won|confirm|good/i.test(value);
  showChoices("good", values, isGood);
  showChoices("bad", values, isBad);
}

get("outcome").addEventListener("change", showOutcomes);

get("settings").addEventListener("submit", async (event) => {
  event.preventDefault();
  const key = getSelected("key");
  const good = getSelected("good");
  const bad = getSelected("bad");
  if (key.length === 0 || good.length === 0 || bad.length === 0) {
    showStatus("Select at least one key column, one good and one bad outcome", true);
    return;
  }
  get("result").hidden = true;
  showStatus("Comparing the copies, large files take one or two minutes");
  try {
    const report = await runStep("compare", {
      oldName: getPath("old"), newName: getPath("new"), key, outcome: get("outcome").value, good, bad,
    });
    showStatus("");
    showReport(report);
  } catch (error) {
    showStatus(error.message, true);
  }
});

// ---------- report ----------

function formatShare(share) {
  if (share === undefined) return "";
  return (100 * share).toFixed(share > 0 && share < 0.01 ? 1 : 0) + "%";
}

function formatNumber(value) {
  return value.toLocaleString("en");
}

// change rate per group with a small bar
function createTable(results, groups, className) {
  const table = createElement("table");
  const header = createElement("tr");
  header.append(createElement("th", "Column"));
  for (const name of groups) header.append(createElement("th", name, "share"));
  header.append(createElement("th", "Examples"));
  table.append(header);

  for (const result of results) {
    const row = createElement("tr");
    row.append(createElement("td", result.column));
    for (const name of groups) {
      const share = result.changed[name];
      const cell = createElement("td", formatShare(share), "share");
      const bar = createElement("i");
      bar.style.width = 100 * (share || 0) + "%";
      cell.append(bar);
      row.append(cell);
    }
    const examples = createElement("td", "", "examples");
    for (const [oldValue, newValue] of (result.examples || []).slice(0, 2)) {
      const example = createElement("div", `${oldValue ?? "empty"} \u2192 ${newValue ?? "empty"}`);
      example.title = example.textContent;   // long values are cut
      examples.append(example);
    }
    row.append(examples);
    table.append(row);
  }

  const box = createElement("div", "", "table " + className);
  box.append(table);
  return box;
}

function showReport(report) {
  const groups = [...report.final_outcomes, "open", "closed before"].filter((name) => report.n_rows[name] > 0);
  const nOutcomes = report.final_outcomes.reduce((sum, name) => sum + report.n_rows[name], 0);
  get("summary").textContent =
    `${formatNumber(nOutcomes)} new outcomes in ${formatNumber(report.rows_in_both)} rows`;

  // changed columns
  const box = get("columns");
  box.replaceChildren(createElement("p", "Share of the rows with a different value in the new copy."));

  // a customer that is still active has no outcome yet
  if (report.not_final.length > 0) {
    const names = report.not_final.join(", ");
    box.append(createElement("p", `Rows still leave these outcomes, so they are not final: ${names}`));
  }

  // the closed rows show which changes have nothing to do with the outcome
  if (report.n_rows["closed before"] < 20) {
    const note = "Fewer than 20 rows had a final outcome in the old copy, " +
      "so a column that changes in all rows is listed as late as well.";
    box.append(createElement("p", note));
  }
  for (const verdict in TITLES) {
    const results = report.columns.filter((result) => result.verdict === verdict);
    if (results.length === 0) continue;
    const [title, text] = TITLES[verdict];
    box.append(createElement("h3", title), createElement("p", text));
    box.append(createTable(results, groups, verdict === "always" ? "calm" : ""));
  }

  // the number of changes says nothing about these columns, their new values do
  if (report.new_values.length > 0) {
    box.append(createElement("h3", "New value depends on the outcome"),
      createElement("p", "Changed in all groups or only in the new copy. Check these by hand."));
    for (const value of report.new_values) {
      const change = `${value.old ?? "empty"} \u2192 ${value.any_value ? "any value" : value.new ?? "empty"}`;
      const note = `${value.column}: ${change} in ${formatShare(value.share)} of the rows with ${value.outcome}, ` +
        `in ${formatShare(value.other_share)} of the other rows`;
      box.append(createElement("p", note));
    }
  }

  // remaining columns and skipped rows
  const stable = report.columns.filter((result) => result.verdict === "stable").map((result) => result.column);
  const lists = [
    ["Stable columns", stable],
    ["Only in the old copy", report.only_in_old_copy],
    ["Only in the new copy, no old values to compare", report.only_in_new_copy],
  ];
  for (const [title, names] of lists) {
    if (names.length > 0) box.append(createElement("h3", title), createElement("p", names.join(", ")));
  }
  if (report.rows_without_unique_key > 0) {
    const nSkipped = formatNumber(report.rows_without_unique_key);
    box.append(createElement("p", `Skipped rows with an empty or duplicate key: ${nSkipped}`));
  }
  if (report.broken_lines > 0) box.append(createElement("p", `Skipped broken lines: ${report.broken_lines}`));
  if (report.latin_1_copy) {
    const note = `The ${report.latin_1_copy} copy is not UTF-8 and was read as Latin-1, special characters were ` +
      "ignored. Save both copies as UTF-8 if the texts are in another alphabet.";
    box.append(createElement("p", note));
  }

  // a loan table without the failed loans looks better than it was
  if (report.missing_rows.length > 0) {
    const nMissing = report.missing_rows.reduce((sum, row) => sum + row.missing, 0);
    const groups = report.missing_rows.slice(0, 5).map(
      (row) => `${row.outcome ?? "empty"} ${formatNumber(row.missing)} of ${formatNumber(row.n_rows)}`);
    const note = `Rows of the old copy that are not in the new copy: ${formatNumber(nMissing)} of ` +
      `${formatNumber(report.rows_in_old_copy)}, by old outcome: ${groups.join(", ")}`;
    box.append(createElement("p", note));
  }

  get("effect").replaceChildren();
  get("measure").hidden = false;
  get("result").hidden = false;
  get("result").scrollIntoView({ behavior: "smooth" });
}

// ---------- model ----------

// open point for the new values, filled point for the old values
function createScale(title, newAuc, oldAuc) {
  const getPosition = (auc) => (100 * (Math.max(auc, MIN_AUC) - MIN_AUC)) / (1 - MIN_AUC) + "%";
  const track = createElement("div", "", "track");
  const points = [[oldAuc, "old"]];
  if (Math.abs(newAuc - oldAuc) > 0.02) {
    points.unshift([newAuc, "new"]);
    const line = createElement("b");
    line.style.left = getPosition(Math.min(newAuc, oldAuc));
    line.style.right = `calc(100% - ${getPosition(Math.max(newAuc, oldAuc))})`;
    track.append(line);
  }
  for (const [auc, className] of points) {
    const point = createElement("span", "", className);
    const label = createElement("em", auc.toFixed(2));
    point.style.left = getPosition(auc);
    label.style.left = getPosition(auc);
    track.append(point, label);
  }
  const row = createElement("div", "", "model");
  row.append(createElement("div", title), track);
  return row;
}

function showEffect(effect) {
  const legend = createElement("p", "", "legend");
  legend.append(createElement("i"), "test on new values", createElement("i", "", "filled"), "test on old values");

  const scale = createElement("div", "", "scale");
  for (const [title, key] of [["New values", "all_columns"], ["Without late columns", "without_late"]]) {
    scale.append(createScale(title, effect[key].test_new[0], effect[key].test_old[0]));
  }
  scale.append(createScale("Old values", effect.old_values[0], effect.old_values[0]));

  const ends = createElement("div", "", "ends");
  const labels = createElement("div");
  labels.append(createElement("span", `AUC ${MIN_AUC}`), createElement("span", "1.0"));
  ends.append(createElement("span"), labels);
  scale.append(ends);
  get("effect").replaceChildren(legend, scale, createElement("p", "An AUC of 0.5 is random guessing."));
}

get("measure").addEventListener("click", async () => {
  get("measure").disabled = true;
  get("effect").replaceChildren(createElement("p", "Training the models, about one minute"));
  try {
    showEffect(await runStep("model"));
    get("measure").hidden = true;
  } catch (error) {
    get("effect").replaceChildren(createElement("p", error.message));
  }
  get("measure").disabled = false;
});

get("save").addEventListener("click", async () => {
  const bytes = await runStep("save", { name: "training.csv" });
  const link = createElement("a");
  link.href = URL.createObjectURL(new Blob([bytes], { type: "text/csv" }));
  link.download = "training.csv";
  link.click();
});
