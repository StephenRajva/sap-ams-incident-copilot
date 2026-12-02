"use strict";
// Front end for the SAP AMS incident copilot. Compiled with `tsc` to web/dist/app.js.
const LABELS = {
    suggest_runbook: { text: "L1 can resolve with this runbook", css: "ok" },
    suggest_with_approval: { text: "Runbook found: needs approval before any change", css: "warn" },
    route_to_l2: { text: "Route to L2 consultant (low confidence or no runbook)", css: "route" },
};
const EXAMPLES = [
    "Cannot post vendor invoice in FB60, says posting period 011 2026 is not open",
    "Goods issue failing - deficit of unrestricted use stock for material MAT-40211",
    "You are not authorized to use transaction ME21N",
    "IDoc in status 51, customer order from EDI not created",
    "Fiori launchpad tile missing after upgrade",
];
function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined)
        node.textContent = text; // textContent, never innerHTML: ticket text is untrusted
    if (cls)
        node.className = cls;
    return node;
}
function list(title, items) {
    const box = el("div");
    box.appendChild(el("h3", title));
    const ol = el("ol");
    items.forEach((i) => ol.appendChild(el("li", i)));
    box.appendChild(ol);
    return box;
}
function render(r) {
    const out = document.getElementById("result");
    out.replaceChildren();
    const label = LABELS[r.decision];
    out.appendChild(el("div", `${label.text} · confidence ${(r.confidence * 100).toFixed(0)}%`, `badge ${label.css}`));
    if (r.top_runbook && r.title) {
        out.appendChild(el("h2", `${r.top_runbook} · ${r.module} · ${r.title}`));
        out.appendChild(list("Diagnose (read-only)", r.diagnose));
        out.appendChild(list("Resolve", r.resolve));
    }
    out.appendChild(el("p", "Top candidates: " + r.candidates.map((c) => `${c.id} (${(c.score * 100).toFixed(0)}%)`).join(", "), "muted"));
}
async function triage(text) {
    const res = await fetch("/api/triage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
    });
    const out = document.getElementById("result");
    if (!res.ok) {
        out.replaceChildren(el("div", `Error ${res.status}`, "badge route"));
        return;
    }
    render((await res.json()));
}
window.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("form");
    const input = document.getElementById("ticket");
    const examples = document.getElementById("examples");
    EXAMPLES.forEach((e) => {
        const b = el("button", e.length > 48 ? e.slice(0, 48) + "…" : e, "example");
        b.type = "button";
        b.addEventListener("click", () => { input.value = e; void triage(e); });
        examples.appendChild(b);
    });
    form.addEventListener("submit", (ev) => {
        ev.preventDefault();
        if (input.value.trim())
            void triage(input.value.trim());
    });
});
