(function () {
  "use strict";
  const bootstrap = new URLSearchParams(location.hash.slice(1));
  history.replaceState(null, "", location.pathname);
  const token = bootstrap.get("token"), task = bootstrap.get("task");
  bootstrap.delete("token");
  document.addEventListener("DOMContentLoaded", function () {
    const byId = id => document.getElementById(id);
    const text = (id, value) => { byId(id).textContent = value; };
    const state = {frame: null, selected: null, query: {kind: "issues"}, cursor: null, view: "issues", document: null, documentCut: null, selectionEpoch: 0, offset: 0, retry: window.astrofairySettings.poll_seconds, busy: false};
    let graph = null, stopped = false;
    const identity = ref => JSON.stringify([ref.store, ref.commit, ref.key]);
    const status = value => text("status", value);
    async function request(path, parameters, method = "GET") {
      const query = new URLSearchParams();
      for (const [key, value] of Object.entries(parameters || {})) query.set(key, typeof value === "string" ? value : canonical(value));
      const response = await fetch(path + (query.size ? "?" + query : ""), {method, headers: {Authorization: "Bearer " + token}, cache: "no-store", credentials: "omit", redirect: "error"});
      const value = await response.json();
      if (!response.ok) { if (response.status === 401) stopped = true; throw new Error(value.error?.code || "view_unavailable"); }
      return value;
    }
    function canonical(value) {
      if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
      if (value !== null && typeof value === "object") return "{" + Object.keys(value).sort().map(k => JSON.stringify(k) + ":" + canonical(value[k])).join(",") + "}";
      return JSON.stringify(value);
    }
    function selectMode(mode) {
      state.view = mode;
      for (const key of ["issues", "neighbors", "plan", "text"]) byId(key).classList.toggle("selected", key === mode);
      byId("graph").hidden = mode === "text"; byId("text-view").hidden = mode !== "text";
    }
    function draw() {
      if (!state.frame) return;
      const frame = state.frame;
      text("text-view", JSON.stringify(frame, null, 2));
      text("count", frame.nodes.length + " facts · " + frame.relations.length + " relationships");
      text("cut", "Cut " + frame.cut.proof.slice(0, 12) + " · " + frame.coverage.status);
      byId("more").hidden = !state.cursor;
      if (state.view === "text") { status(frame.coverage.status + " authorized projection · text representation"); return; }
      const nodes = new Map(frame.nodes.map(n => [identity(n.ref), {data: {id: identity(n.ref), label: n.label, kind: n.kind, ref: n.ref}, classes: n.indications.length ? "attention" : ""}]));
      let relations = frame.relations;
      if (state.view === "plan") {
        if (!state.selected || state.selected.kind !== "plan") { status("Select a Plan node, then choose Plan dependencies."); return; }
        relations = relations.filter(r => identity(r.anchor) === identity(state.selected.ref) && r.kind === "plan.depends_on");
      }
      const edges = [];
      for (const r of relations) {
        for (const ref of [r.source, r.target]) if (!nodes.has(identity(ref))) nodes.set(identity(ref), {data: {id: identity(ref), label: "Reference only", ref}, classes: "reference"});
        edges.push({data: {id: identity(r.ref), source: identity(r.source), target: identity(r.target), label: r.kind, anchor: r.anchor}});
      }
      if (graph) graph.destroy();
      try {
        if (typeof window.cytoscape !== "function") throw new Error("renderer_unavailable");
        graph = window.cytoscape({container: byId("graph"), elements: [...nodes.values(), ...edges], minZoom: 0.15, maxZoom: 3,
          style: [{selector: "node", style: {"background-color": "#71988c", "label": "data(label)", "font-size": 10, "color": "#2c454a", "text-wrap": "wrap", "text-max-width": 135, "text-valign": "bottom", "text-margin-y": 9, "width": 25, "height": 25}},
            {selector: "node.attention", style: {"background-color": "#c58a44", "border-width": 5, "border-color": "#fae9d2"}},
            {selector: "node.reference", style: {"background-color": "#f5f7f4", "border-width": 1, "border-color": "#91a39b", "border-style": "dashed"}},
            {selector: "edge", style: {"width": 1.1, "line-color": "#c6d7d1", "target-arrow-color": "#a3bdb2", "target-arrow-shape": "triangle", "curve-style": "bezier"}},
            {selector: ":selected", style: {"border-width": 3, "border-color": "#265d52", "background-color": "#326e62"}}],
          layout: {name: "grid", padding: 55, avoidOverlap: true}, wheelSensitivity: 0.25});
        graph.on("tap", "node", event => inspect(event.target.data()));
        status(frame.coverage.status + " authorized projection · " + (frame.coverage.boundaries.join(", ") || "no reported boundary"));
      } catch (_error) {
        stopped = true; selectMode("text"); status("Graph renderer unavailable. Text remains readable; no security settings were changed.");
      }
    }
    async function load(options = {}) {
      if (state.busy || stopped) return;
      state.busy = true;
      try {
        const parameters = {q: canonical(state.query)};
        if (options.sameCut && state.frame) parameters.cut = canonical(state.frame.cut);
        if (options.more && state.cursor) parameters.cursor = state.cursor;
        const frame = await request("/v1/frame", parameters);
        if (options.more && state.frame) {
          const dedup = (a, b) => [...new Map([...a, ...b].map(x => [identity(x.ref), x])).values()];
          frame.nodes = dedup(state.frame.nodes, frame.nodes); frame.relations = dedup(state.frame.relations, frame.relations);
        }
        state.frame = frame; state.cursor = frame.coverage.next_cursor; state.retry = window.astrofairySettings.poll_seconds; draw();
      } catch (error) { state.retry = window.astrofairySettings.poll_backoff_seconds; status("Read unavailable: " + error.message + ". The displayed cut was retained."); }
      finally { state.busy = false; }
    }
    async function fragment() {
      if (!state.document || !state.frame) return;
      try {
        const value = await request("/v1/document", {document: state.document.document, cut: canonical(state.documentCut), offset: String(state.offset)});
        text("detail", value.result.text); state.offset = value.result.next_offset;
        byId("detail-more").hidden = state.offset === null;
      } catch (error) { status("Detail unavailable: " + error.message); }
    }
    async function inspect(node) {
      if (!node.kind || !state.frame) { status("This endpoint is a reference only; it does not grant access."); return; }
      const epoch = ++state.selectionEpoch, cut = state.frame.cut;
      state.selected = node; text("selection", node.kind); text("hint", node.label);
      byId("issues-list").replaceChildren();
      for (const item of state.frame.nodes.find(n => identity(n.ref) === identity(node.ref))?.indications || []) {
        const p = document.createElement("p"); p.textContent = item.code; byId("issues-list").appendChild(p);
      }
      try {
        const value = await request("/v1/record", {ref: canonical(node.ref), cut: canonical(cut)});
        if (epoch !== state.selectionEpoch) return;
        state.documentCut = cut; state.document = value.document; state.offset = 0; await fragment();
      } catch (error) { status("Record unavailable: " + error.message); }
    }
    byId("refresh").addEventListener("click", () => load());
    byId("issues").addEventListener("click", () => { selectMode("issues"); state.query = {kind: "issues"}; load(); });
    byId("neighbors").addEventListener("click", () => { if (!state.selected) return status("Select a node first."); selectMode("neighbors"); state.query = {kind: "neighborhood", roots: [state.selected.ref], direction: "both", depth: 1}; load({sameCut: true}); });
    byId("plan").addEventListener("click", () => { selectMode("plan"); if (!state.selected || state.selected.kind !== "plan") return draw(); state.query = {kind: "neighborhood", roots: [state.selected.ref], depth: 2}; load({sameCut: true}); });
    byId("text").addEventListener("click", () => { selectMode("text"); draw(); });
    byId("more").addEventListener("click", () => load({more: true, sameCut: true}));
    byId("detail-more").addEventListener("click", () => fragment());
    async function heartbeat() { if (stopped) return; try { await request("/v1/lease", {}, "POST"); } catch (error) { status("Session unavailable: " + error.message); } if (!stopped) setTimeout(heartbeat, window.astrofairySettings.heartbeat_seconds * 1000); }
    async function poll() { if (stopped) return; if (state.view === "issues") await load(); if (!stopped) setTimeout(poll, state.retry * 1000); }
    if (!token || !task) { stopped = true; status("No authenticated local session. Open this view through the trusted host."); return; }
    text("task", "Task " + task); heartbeat(); poll();
  });
})();
