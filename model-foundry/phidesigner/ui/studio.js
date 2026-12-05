"use strict";
const get = (id) => document.getElementById(id);
const form = get("brief");
const names = {
  poster: "Poster", geometric: "Geometric artwork", interface: "Interface",
  dashboard: "Dashboard", brand: "Brand composition", invitation: "Invitation",
  editorial: "Editorial", responsive: "Responsive layout", slide: "Presentation slide",
};
const metrics = {
  valid: "Artifact validity", canvas_compliance: "Margin compliance", overlap_free: "Overlap free",
  alignment: "Alignment", spacing: "Spacing", contrast: "Text contrast",
  role_fulfillment: "Semantic roles", hierarchy: "Hierarchy", legibility: "Estimated font fit",
  intent_adherence: "Intent adherence",
};
let lastResult;
const urls = new Map();

function artifactUrl(kind, svg) {
  const previous = urls.get(kind);
  if (previous) URL.revokeObjectURL(previous);
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  urls.set(kind, url);
  return url;
}

function inspect() {
  if (!lastResult) return;
  const result = lastResult[get("selection").value];
  const rows = Object.entries(metrics).map(([key, label]) => {
    const row = document.createElement("div");
    const title = document.createElement("dt");
    const value = document.createElement("dd");
    const score = result.critique.metrics[key];
    title.textContent = label;
    value.textContent = score === null ? "—" : score.toLocaleString(undefined, {
      style: "percent", maximumFractionDigits: 1,
    });
    row.append(title, value);
    return row;
  });
  get("metrics").replaceChildren(...rows);
  const doc = result.proposal.artifact;
  const groups = doc.groups.map((group) => {
    const line = document.createElement("li");
    const roles = group.members.map((id) => doc.elements.find((el) => el.id === id).role);
    line.textContent = "Row " + group.id.split("-")[1] + " · " + roles.join(" / ");
    return line;
  });
  get("grammar").replaceChildren(...groups);
  get("relationships").textContent = doc.relationships.length + " ordering and alignment constraints";
  get("steps").textContent = lastResult.refinement.steps.length + " accepted refinement steps";
}

async function generate() {
  get("generate").disabled = true;
  get("next").disabled = true;
  get("status").textContent = "Generating…";
  const intent = { schema: "phidesign.brief.v1" };
  for (const [name, value] of new FormData(form)) {
    intent[name] = name === "objective" ? value : Number(value);
  }
  try {
    const res = await fetch("/api/generate", { method: "POST", headers: {
      "Content-Type": "application/json",
    }, body: JSON.stringify(intent) });
    const data = await res.json();
    if (!res.ok) throw Error(data.error);
    lastResult = data;
    for (const kind of ["initial", "refined"]) {
      const target = get(kind);
      target.src = artifactUrl(kind, data[kind].svg);
      target.hidden = false;
    }
    get("status").textContent = intent.width + " × " + intent.height + " px · Seed " + intent.seed;
    get("json").disabled = false;
    get("svg").disabled = false;
    inspect();
  } catch (error) {
    get("status").textContent = error.message;
  } finally {
    get("generate").disabled = false;
    get("next").disabled = false;
  }
}

function download(ext) {
  const kind = get("selection").value;
  const design = lastResult[kind];
  const url = ext === "json" ? URL.createObjectURL(new Blob(
    [JSON.stringify(design.proposal.artifact, null, 2) + "\n"], { type: "application/json" },
  )) : urls.get(kind);
  const link = document.createElement("a");
  link.href = url;
  link.download = "phidesigner-" + kind + "." + ext;
  link.click();
  if (ext === "json") setTimeout(() => URL.revokeObjectURL(url), 1000);
}

form.addEventListener("submit", (event) => { event.preventDefault(); generate(); });
get("next").addEventListener("click", () => {
  const seed = form.elements.seed;
  if (form.reportValidity()) {
    seed.value = (Number(seed.value) + 1) % (2 ** 31);
    form.requestSubmit();
  }
});
get("selection").addEventListener("change", inspect);
get("json").addEventListener("click", () => download("json"));
get("svg").addEventListener("click", () => download("svg"));
fetch("/api/model").then((res) => {
  if (!res.ok) throw Error("Checkpoint unavailable");
  return res.json();
}).then((model) => {
  const items = model.objectives.map((key) => new Option(names[key], key));
  form.elements.objective.replaceChildren(...items);
  get("runtime").textContent = model.backend + " · " + model.version + " · " + model.checkpoint_sha256.slice(0, 12);
  generate();
}).catch((error) => { get("status").textContent = error.message; });
