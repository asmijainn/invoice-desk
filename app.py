"""Dashboard.  Start with:  streamlit run app.py"""
import json
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from apdesk import config
from apdesk.extract import ai_provider
from apdesk.models import inr
from apdesk.pipeline import process, run
from apdesk.read import page_images
from apdesk.store import ROOT, Store

load_dotenv(ROOT / ".env")
st.set_page_config(page_title="Invoice desk", page_icon="🧾", layout="wide")


@st.cache_resource
def get_store():
    return Store()


@st.cache_data
def preview(path, mtime):
    return page_images(path, 1.6)[0]


store = get_store()
ICON = {"ok": "✅", "note": "🟡", "problem": "🛑", "PASS": "✅", "NOTE": "🟡", "FAIL": "🛑", "SKIP": "➖"}
BOX = {"APPROVE": st.success, "HOLD": st.warning, "RETURN": st.info, "REJECT": st.error}
WORD = {"APPROVE": "Approve for payment", "HOLD": "Hold for a person", "RETURN": "Return to vendor", "REJECT": "Reject"}


def checks_table(checks):
    st.table(pd.DataFrame([{"Check": f"{ICON[c['status']]} {c['name']}", "What we found": c["detail"]} for c in checks]).set_index("Check"))


def show_step_data(step):
    d = step["data"]
    if isinstance(d, str):
        st.code(d, language=None)
    elif isinstance(d, dict) and "vendor_name" in d:
        fields = {k: v for k, v in d.items() if k not in ("lines", "net", "taxes")}
        fields["taxes"] = ", ".join(f"{k} {inr(v)}" for k, v in d["taxes"].items()) or None
        st.dataframe(pd.DataFrame([{"Field": k.replace("_", " "), "Value": "not found" if v is None else str(v)} for k, v in fields.items()]), hide_index=True, width="stretch")
        if d["lines"]:
            st.dataframe(pd.DataFrame(d["lines"]), hide_index=True, width="stretch")
    elif isinstance(d, dict):
        show_math(d)
    elif isinstance(d, list) and d and "status" in d[0]:
        for c in d:
            st.markdown(f"{ICON[c['status']]} **{c['name']}**: {c['detail']}")
    elif isinstance(d, list) and d:
        st.dataframe(pd.DataFrame(d), hide_index=True, width="stretch")


def show_math(m):
    st.dataframe(pd.DataFrame([{"PO balance": k, "Amount": inr(v)} for k, v in m.items() if k != "earlier"]), hide_index=True, width="stretch")
    if m["earlier"]:
        st.caption("Already billed on this PO: " + ", ".join(m["earlier"]))


def show_steps(steps):
    for i, s in enumerate(steps, 1):
        with st.expander(f"{ICON[s['level']]} **{i}. {s['name']}**: {s['summary']}"):
            show_step_data(s)
            st.caption(f"{s['ms']} ms")


def show_result(r):
    BOX[r["decision"]](f"### {WORD[r['decision']]}\n{r['headline']}\n\n**Next step:** {r['next_action']}  \n**Who:** {r['owner']}")
    steps, checks, message, raw = st.tabs(["What happened", "All checks", "Drafted message", "Raw output"])
    with steps:
        show_steps(r["steps"])
    with checks:
        checks_table(r["checks"])
    with message:
        st.code(r["message"], language=None) if r["message"] else st.write("No message needed for this decision.")
    with raw:
        st.json({k: r[k] for k in ("decision", "headline", "owner", "next_action", "po_number", "engine", "invoice", "po_math", "checks")}, expanded=1)


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Settings")
    provider = ai_provider()
    use_ai = st.toggle("Use AI to read invoices", value=bool(provider), disabled=not provider, help="Add a key to .env to switch this on. Decisions are always made by rules.")
    st.caption(f"Reader: {provider + ' (AI)' if use_ai else 'built-in parser, works offline'}")
    pause = st.slider("Pause between steps (seconds)", 0.0, 1.5, 0.4, 0.1)
    if st.button("Reset demo", width="stretch", help="Clears all results and reloads the PO spreadsheet"):
        store.reset()
        get_store.clear()
        st.session_state.clear()
        st.rerun()

st.title("Invoice desk")
tab_run, tab_queue, tab_data, tab_rules = st.tabs(["Process an invoice", "Results and queue", "PO spreadsheet", "Rules"])

# ---------------------------------------------------------------- process
with tab_run:
    samples = sorted((ROOT / "invoices").glob("*.pdf"))
    a, b = st.columns(2)
    pick = a.selectbox("Sample invoice", samples, format_func=lambda p: p.stem.replace("_", " "))
    up = b.file_uploader("Or drop in your own PDF", type="pdf")
    path = pick
    if up:
        folder = Path(tempfile.gettempdir()) / "invoice_desk_uploads"
        folder.mkdir(exist_ok=True)
        path = folder / Path(up.name).name
        path.write_bytes(up.getvalue())
    c1, c2, _ = st.columns([1, 1, 2])
    go = c1.button("Process this invoice", type="primary", width="stretch")
    everything = c2.button("Process all samples", width="stretch")

    if everything:
        bar = st.progress(0.0)
        for i, p in enumerate(samples, 1):
            bar.progress(i / len(samples), f"Processing {p.name}")
            process(p, store, use_ai)
        st.session_state.pop("last", None)
        bar.empty()
        st.success(f"Processed {len(samples)} invoices. Open **Results and queue** to see them.")

    left, right = st.columns([5, 7])
    with left:
        try:
            st.image(preview(str(path), path.stat().st_mtime), width="stretch")
        except Exception:
            st.error("This file could not be opened as a PDF.")
            go = False
    with right:
        if go:
            live, gen = st.container(), run(path, store, use_ai)
            with live:
                while True:
                    with st.spinner("Working"):
                        try:
                            s = next(gen)
                            time.sleep(pause)
                        except StopIteration as e:
                            st.session_state["last"] = (str(path), json.loads(json.dumps(asdict(e.value), default=str)))
                            break
                    st.markdown(f"{ICON[s.level]} **{s.name}**: {s.summary}")
            st.rerun()
        last = st.session_state.get("last")
        if last and last[0] == str(path):
            show_result(last[1])
        else:
            st.info("Press **Process this invoice** to watch each step run.")

# ---------------------------------------------------------------- queue
with tab_queue:
    runs = store.runs()
    if not runs:
        st.info("Nothing processed yet.")
    else:
        cols = st.columns(4)
        for col, (label, key) in zip(cols, (("Approved", "APPROVED"), ("On hold", "ON HOLD"), ("Returned", "RETURNED"), ("Rejected", "REJECTED"))):
            group = [r for r in runs if r["final"] == key]
            col.metric(label, len(group), inr(sum(r["total"] or 0 for r in group)), delta_color="off", delta_arrow="off")
        st.dataframe(pd.DataFrame([{"Run": r["id"], "File": r["file"], "Vendor": r["vendor"], "Invoice": r["invoice_number"], "Total": inr(r["total"]), "Status": r["final"].capitalize(),
                                    "With": r["owner"], "Why": r["headline"], "Human note": r["resolved_note"]} for r in runs]), hide_index=True, width="stretch")
        chosen = st.selectbox("Open a result", runs, format_func=lambda r: f"Run {r['id']}: {r['file']} ({r['final'].lower()})")
        if chosen["final"] == "ON HOLD":
            res = json.loads(chosen["result"])
            with st.form(f"resolve{chosen['id']}"):
                st.markdown(f"**Your decision.** Asked of: {chosen['owner']}")
                table = next((s["data"] for s in res["steps"] if s["name"] == "Find the purchase order"), None) or []
                options = [t["PO"] for t in table if "PO" in t] if not chosen["po_number"] else []
                po = st.selectbox("Which PO is this for?", options, index=None) if options else chosen["po_number"]
                security = any(c["outcome"] == "SECURITY_HOLD" for c in res["checks"])
                called = st.checkbox("I called the vendor on the number already on file and confirmed the details") if security else True
                note = st.text_input("Reason (kept in the log)")
                x, y, _ = st.columns([1, 1, 3])
                yes, no = x.form_submit_button("Approve", type="primary", width="stretch"), y.form_submit_button("Reject", width="stretch")
                if yes or no:
                    if not note.strip():
                        st.error("Write a reason first.")
                    elif yes and not po:
                        st.error("Choose the PO first, so its balance is updated.")
                    elif yes and not called:
                        st.error("Confirm the call to the vendor first.")
                    else:
                        store.resolve(chosen["id"], yes, note.strip(), po)
                        st.rerun()
        show_result(json.loads(chosen["result"]))

# ---------------------------------------------------------------- data and rules
with tab_data:
    st.caption("data/procurement.xlsx. Edit it in Excel, then press Reset demo to reload it.")
    rows = []
    for po in store.pos.values():
        done = sum(h["net"] for h in store.billed(po["po_number"]))
        rows.append({"PO": po["po_number"], "Vendor": store.vendors[po["vendor_id"]]["Vendor Name"], "Items": ", ".join(l["description"] for l in po["lines"]), "Ship to": po["ship_to"],
                     "Status": po["status"], "Value": inr(po["value"]), "Billed": inr(done), "Left": inr(po["value"] - done)})
    st.subheader("Purchase orders")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", height=460)
    st.subheader("Vendors")
    st.dataframe(pd.DataFrame(store.vendors.values()).astype(str), hide_index=True, width="stretch")
    st.subheader("Invoices paid before today")
    st.dataframe(pd.DataFrame([{"Invoice": h["invoice_number"], "PO": h["po_number"], "Date": h["date"], "Period": h["period"], "Net": inr(h["net"]), "Status": h["status"]} for h in store.history.values()]), hide_index=True, width="stretch")

with tab_rules:
    st.markdown(f"""
| Rule | Setting |
|---|---|
| Over-billing allowed on a whole PO | {config.PO_TOLERANCE_PCT:.0%} or {inr(config.PO_TOLERANCE_MAX)}, whichever is smaller |
| Unit price above the PO | up to {config.PRICE_TOLERANCE_PCT:.0%} |
| Largest invoice approved without a person | {inr(config.AUTO_APPROVE_LIMIT)} |
| Duplicate score that causes a hold | {config.DUPLICATE_HOLD} |
| Guessing a missing PO | score of at least {config.IMPLIED_PO_MIN}, and ahead of the next PO by {config.IMPLIED_PO_LEAD} |

**When several checks fail**, the most serious one decides: security hold, then reject, then return to vendor, then hold.
Security comes first so that we never write back to a possible impostor.

**AI reads, rules decide.** AI is only used to turn the PDF into fields. Values it returns must appear on the page, or the invoice is held.
""")
    st.markdown("**Duplicate points**")
    st.dataframe(pd.DataFrame([{"Signal": k, "Points": v} for k, v in {**config.DUPLICATE_POINTS, "different service period": config.DIFFERENT_PERIOD_POINTS}.items()]), hide_index=True)
