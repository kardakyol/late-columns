// runs the python code of this repository in the browser

const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
const MODULES = ["compare.py", "effect.py", "files.py", "query.py", "report.py", "training_table.py", "verdict.py"];

let python = null;

async function loadPython() {
  const { loadPyodide } = await import(PYODIDE_URL);
  python = await loadPyodide();
  await python.loadPackage(["duckdb", "numpy", "pandas"]);

  // package and page.py
  python.FS.mkdirTree("/home/pyodide/late_columns");
  for (const name of MODULES) {
    const response = await fetch("late_columns/" + name);
    python.FS.writeFile("late_columns/" + name, await response.text());
  }
  const response = await fetch("page.py");
  python.FS.writeFile("page.py", await response.text());
  python.runPython("import page");
}

function callPython(name, ...values) {
  const page = python.pyimport("page");
  return page[name](...values.map((value) => (Array.isArray(value) ? python.toPy(value) : value)));
}

// one function of page.py per step
const steps = {
  async inspect({ oldName, oldBytes, newName, newBytes }) {
    python.FS.writeFile(oldName, oldBytes);
    python.FS.writeFile(newName, newBytes);
    return JSON.parse(callPython("inspect_files", oldName, newName));
  },
  async compare({ oldName, newName, key, outcome, good, bad }) {
    return JSON.parse(callPython("run_comparison", oldName, newName, key, outcome, good, bad));
  },
  async model() {
    await python.loadPackage("scikit-learn");
    return JSON.parse(callPython("run_model"));
  },
  async save({ name }) {
    callPython("save_table", name);
    return python.FS.readFile(name);
  },
};

// last line of the python traceback
function getMessage(error) {
  const lines = String(error.message).trim().split("\n");
  return lines[lines.length - 1].replace(/^ValueError: /, "");
}

const ready = loadPython();

self.onmessage = async (event) => {
  try {
    await ready;
  } catch (error) {
    self.postMessage({ error: "Python could not be loaded. The browser is too old or cdn.jsdelivr.net is blocked." });
    return;
  }
  try {
    const result = await steps[event.data.step](event.data);
    self.postMessage({ result });
  } catch (error) {
    self.postMessage({ error: getMessage(error) });
  }
};
