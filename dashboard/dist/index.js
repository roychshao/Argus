(function () {
  "use strict";
  // Argus dashboard tab — pipeline view + per-stage drawer (Task 6).
  // Plain IIFE, no build step. React + hooks + fetch come ONLY from the
  // Hermes dashboard SDK (window.__HERMES_PLUGIN_SDK__); nothing is bundled.

  var registry = window.__HERMES_PLUGINS__;
  var SDK = window.__HERMES_PLUGIN_SDK__;

  // --- guards (plan constraint: never crash on an older/absent SDK) -----
  if (!registry || typeof registry.register !== "function") {
    // No plugin host at all: stay silent-but-traceable, DOM-free no-op.
    console.info("argus: dashboard plugin registry absent — tab not registered.");
    return;
  }
  if (!SDK || !SDK.React || typeof SDK.React.createElement !== "function") {
    // Registrable but no React: render a one-line notice (array-of-string
    // return is DOM- and createElement-free, so this path cannot throw).
    registry.register("argus", function ArgusNeedsSdk() {
      return ["Argus needs a newer Hermes dashboard SDK to show runs."];
    });
    return;
  }

  var React = SDK.React;
  var h = React.createElement;
  var hooks = SDK.hooks || {};
  var useState = hooks.useState;
  var useEffect = hooks.useEffect;
  if (typeof useState !== "function" || typeof useEffect !== "function") {
    registry.register("argus", function ArgusNeedsSdk() {
      return ["Argus needs a newer Hermes dashboard SDK (hooks) to show runs."];
    });
    return;
  }

  var API = "/api/plugins/argus"; // Task 5 router mount point
  var TOOL_CAP = 500;             // drawer tool list cap (+N more line)
  var GLYPH = { done: "\u2705", running: "\uD83D\uDFE2", failed: "\u274C" }; // ✅ 🟢 ❌ ; unknown/none -> ◌

  var fetchJSON = SDK.fetchJSON || function (url) {
    // Fallback per brief: relative fetch, no auth injection available.
    return fetch(url).then(function (r) {
      if (!r.ok) {
        var e = new Error(String(r.status));
        e.status = r.status;
        throw e;
      }
      return r.json();
    });
  };

  var components = SDK.components || {};
  var Card = components.Card || function (p) {
    return h("div", { className: "argus-card" }, p.children);
  };
  var Badge = components.Badge || function (p) {
    return h("span", { className: "argus-badge argus-badge--" + (p.tone || "muted") }, p.children);
  };

  var isoTimeAgo = (SDK.utils && typeof SDK.utils.isoTimeAgo === "function")
    ? SDK.utils.isoTimeAgo
    : null;

  // --- tiny helpers ------------------------------------------------------
  function glyph(status) {
    return GLYPH[status] || "\u25CC"; // ◌
  }

  function ago(iso) {
    if (!iso) return null;
    if (isoTimeAgo) {
      try { return isoTimeAgo(iso); } catch (err) { /* fall through */ }
    }
    return iso;
  }

  function queryParam(name) {
    try {
      return new URLSearchParams(window.location.search).get(name);
    } catch (err) {
      return null;
    }
  }

  function statusText(s) {
    return s ? s : "unknown";
  }

  // ?drawer= deep-link is consumed EXACTLY ONCE, by the first detail load;
  // switching runs afterwards must not re-open the drawer (Task 7 polish 1).
  var pendingDrawer = queryParam("drawer");
  function consumeDrawerParam() {
    var d = pendingDrawer;
    pendingDrawer = null;
    return d;
  }

  // --- drawer --------------------------------------------------------------
  function Drawer(props) {
    var stage = props.stage;
    var w = stage.worker || {};
    var tools = w.tools || [];
    var shown = tools.slice(0, TOOL_CAP);
    // Real total from Worker.tools_total (server-side 500 cap; final-review
    // wave 3); older payloads without the field fall back to list length.
    var total = typeof w.tools_total === "number" ? w.tools_total : tools.length;
    var more = total - shown.length;
    return h("div", { className: "argus-drawer", "data-stage": stage.name },
      h("button", {
        className: "argus-close", type: "button",
        onClick: props.onClose, "aria-label": "Close details"
      }, "\u2715"),
      h("h4", null, "Goal"),
      h("pre", { className: "argus-pre" }, w.goal || "\u2014"),
      h("h4", null, "Final summary"),
      h("pre", { className: "argus-pre" }, w.summary || "\u2014"),
      h("h4", null, "Tools (" + tools.length + ")"),
      shown.length === 0
        ? h("p", { className: "argus-more" }, "no tool calls recorded")
        : h("ul", { className: "argus-tools" }, shown.map(function (t, i) {
            return h("li", { key: i },
              h("span", null, t.ok ? "\u2705" : "\u274C"),
              h("span", { className: "argus-tool-name" }, t.name));
          })),
      more > 0 ? h("p", { className: "argus-more" }, "+" + more + " more") : null);
  }

  // --- pipeline row ----------------------------------------------------------
  function Row(props) {
    var stage = props.stage;
    var w = stage.worker || {};
    var metaBits = [];
    if (w.model) metaBits.push(w.model);
    var el = ago(stage.ended || stage.started);
    if (el) metaBits.push(el);
    metaBits.push(statusText(stage.status));
    return h("div", { className: "argus-stage" },
      h("button", {
        className: "argus-row", type: "button",
        "aria-expanded": props.open ? "true" : "false",
        onClick: props.onToggle
      },
        h("span", { className: "argus-glyph", "aria-hidden": "true" }, glyph(stage.status)),
        h("span", { className: "argus-row-main" },
          h("span", { className: "argus-stage-name", title: stage.name || "" }, stage.name || "(unnamed stage)"),
          h("span", { className: "argus-meta" }, metaBits.join(" \u00B7 "))),
        h("span", { className: "argus-kind argus-kind--" + (stage.kind || "other") },
          stage.kind || "other")),
      props.open ? h(Drawer, { stage: stage, onClose: props.onClose }) : null);
  }

  // --- detail column ---------------------------------------------------------
  function Detail(props) {
    var detail = props.detail;
    if (!detail) return h("p", { className: "argus-empty" }, "loading\u2026");
    if (props.notFound) {
      return h("p", { className: "argus-notice" },
        "unknown session — no run with this id.");
    }
    var lines = [];
    if (detail.methodology !== "superpowers") {
      lines.push(h("p", { className: "argus-notice", key: "fb" },
        "unrecognized: plain run \u2014 no methodology signals matched."));
    }
    var stages = detail.stages || [];
    if (stages.length === 0) {
      lines.push(h("p", { className: "argus-empty", key: "e" }, "no stages recorded"));
    }
    stages.forEach(function (s, i) {
      // Composite identity (final-review wave 2): sources emits name="" for
      // every unnamed delegate, so keying the open state on s.name alone
      // toggled ALL unnamed drawers together. ?drawer= still matches named
      // stages only (unnamed stages are not deep-linkable by design).
      var key = s.name || ("stage-" + i);
      lines.push(h(Row, {
        key: i, stage: s,
        open: props.openStage === key,
        onToggle: function () { props.onToggle(props.openStage === key ? null : key); },
        onClose: function () { props.onToggle(null); }
      }));
    });
    return h("div", { className: "argus-pipeline" }, lines);
  }

  // --- page ---------------------------------------------------------------------
  function ArgusPage() {
    var listS = useState(null);   // {runs, warnings} | null | {error}
    var selS = useState(null);    // selected session_id
    var detS = useState(null);    // detail dict | {notFound:true} | null
    var openS = useState(null);   // open drawer stage-name | null
    var list = listS[0], runs = list && list.runs;
    var selected = selS[0], setSelected = selS[1];
    var detail = detS[0], setDetail = detS[1];
    var openStage = openS[0], setOpenStage = openS[1];

    useEffect(function () {
      var cancelled = false;
      fetchJSON(API + "/runs").then(function (data) {
        if (cancelled) return;
        listS[1]({ runs: data.runs || [], warnings: data.warnings || [] });
        var deep = queryParam("run");
        var first = (data.runs || [])[0];
        setSelected(deep || (first && first.session_id) || null);
      }).catch(function (err) {
        if (!cancelled) listS[1]({ error: String(err && err.message || err) });
      });
      return function () { cancelled = true; };
    }, []);

    useEffect(function () {
      if (!selected) { setDetail(null); return; }
      var cancelled = false;
      setDetail(null);
      setOpenStage(consumeDrawerParam()); // deep-link ?drawer=<stage name>, once only
      fetchJSON(API + "/runs/" + encodeURIComponent(selected)).then(function (data) {
        if (!cancelled) setDetail(data);
      }).catch(function (err) {
        if (cancelled) return;
        setDetail(err && err.status === 404 ? { notFound: true } : { error: String(err && err.message || err) });
      });
      return function () { cancelled = true; };
    }, [selected]);

    if (!list) return h("div", { className: "argus-page" }, h("p", { className: "argus-empty" }, "loading\u2026"));
    if (list.error) {
      return h("div", { className: "argus-page" },
        h("p", { className: "argus-notice" }, "Could not read Argus data: " + list.error));
    }

    var warnings = (list.warnings || []).map(function (wtxt, i) {
      return h("div", { className: "argus-warnings", key: i }, "warning: " + wtxt);
    });

    if (runs.length === 0) {
      return h("div", { className: "argus-page" }, h(Card, null, warnings,
        h("p", { className: "argus-empty" },
          "No sessions yet \u2014 Argus replays past runs from your Hermes home. " +
          "Have a chat or kick off a superpowers run, then reload this tab.")));
    }

    var known = runs.some(function (r) { return r.session_id === selected; });
    // Unknown ?run= must NOT fall back to runs[0]'s identity (Task 7 polish 2):
    // header and detail say 'unknown session'; a child-session deep link keeps
    // the detail (resolved server-side) and shows its own row in the picker.
    var sel = known
      ? runs.filter(function (r) { return r.session_id === selected; })[0]
      : (detail && !detail.notFound && !detail.error ? detail : null);
    var options = runs.map(function (r) {
      return h("option", { key: r.session_id, value: r.session_id },
        (r.title || r.session_id) + " \u00B7 " + r.stages_done + "/" + r.stages_total);
    });
    if (!known) {
      options.unshift(h("option", { key: "__selected__", value: selected },
        (sel && (sel.title || sel.session_id)) || "unknown session"));
    }
    var selDetailErr = detail && detail.error
      ? h("p", { className: "argus-notice" }, "Could not read run: " + detail.error) : null;

    return h("div", { className: "argus-page" }, h(Card, null,
      warnings,
      h("div", { className: "argus-picker" },
        h("select", {
          "aria-label": "Select run",
          value: selected,
          onChange: function (ev) { setSelected(ev.target.value); }
        }, options),
        sel ? h(Badge, { tone: sel.methodology === "superpowers" ? "teal" : "muted" },
          sel.methodology === "superpowers" ? "superpowers" : "unrecognized") : null),
      selDetailErr,
      h(Detail, {
        detail: detail,
        notFound: !!(detail && detail.notFound),
        openStage: openStage,
        onToggle: setOpenStage
      })));
  }

  registry.register("argus", ArgusPage);
})();
