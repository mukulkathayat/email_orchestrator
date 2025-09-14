import os
import json
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv



# Load .env from project root if present (../.env relative to app.py)
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path=env_path, override=False)


if os.getenv("AZURE_OPENAI_API_KEY"):
    os.environ.pop("OPENAI_API_KEY", None)

# Import core modules **after** env is loaded and set
from core import ingest, classify, actions, state

st.set_page_config(page_title="Email Behavior Orchestrator (LLM + LangSmith)", layout="wide")
DATA_DIR = Path(__file__).parent / "data"

with st.sidebar:
    st.title("⚙️ Settings")
    st.caption("Env is loaded from .env if present; temporary local defaults are set in code for testing.")
    try:
        from langsmith import Client
        ls_client = Client()
        me = ls_client.who_am_i() or {}
        user_email = (me.get("user") or {}).get("email") or "unknown"
        st.success(f"LangSmith ✓ as {user_email}")
        if st.button("Test LangSmith trace"):
            from langsmith.run_trees import RunTree
            rt = RunTree(name="ls-smoke-test", inputs={"ping": True}, project_name=os.getenv("LANGSMITH_PROJECT", "default"), tags=["smoke"])
            rt.end(outputs={"ok": True})
            st.toast("Trace sent. Check LangSmith project.")
    except Exception as e:
        st.error(f"LangSmith ✗ {e}")

st.title("Email Behavior Orchestrator")
st.caption("LLM-driven classification and reply suggestions with human approval. Traced to LangSmith.")

# --- Load threads
threads = ingest.load_threads(DATA_DIR / "threads.json")

# --- Simulate inbound email ---
st.subheader("📥 Simulate a new inbound email")
col1, col2 = st.columns(2)
with col1:
    from_email = st.text_input("From (customer)", value="guest@example.com")
    subject = st.text_input("Subject", value="Corporate stay plan (Oct–Dec)")
with col2:
    thread_choice = st.selectbox("Target thread (or create new)", options=["<Create new>"] + [t["thread_id"] for t in threads])
body = st.text_area("Body", height=140, value="Hi team, can you share updated prices including breakfast and late checkout? Add Raj for paperwork.")

if st.button("➕ Add inbound to system"):
    if thread_choice == "<Create new>":
        new_id = f"T-{1000 + len(threads) + 1}"
        thread = {
            "thread_id": new_id,
            "participants": [from_email, "sales@company.com"],
            "labels": ["campaign:demo"],
            "meta": {"hotel": "Unknown"},
            "messages": []
        }
        threads.append(thread)
    else:
        thread = next(t for t in threads if t["thread_id"] == thread_choice)

    msg = {
        "id": f"m{len(thread['messages'])+1}",
        "ts": __import__("datetime").datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "from": from_email,
        "text": f"Subject: {subject}\n{body}"
    }
    thread["messages"].append(msg)
    ingest.save_threads(DATA_DIR / "threads.json", threads)
    # Remember the thread we just updated and force a rerun so the UI sees the new message
    st.session_state["selected_thread_id"] = thread["thread_id"]
    st.session_state["force_refresh"] = True
    st.rerun()

st.divider()

# --- Pick a thread to triage
st.subheader("🧵 Select a thread to triage")
thread_ids = [t["thread_id"] for t in threads]
# Compute default index from session state if available
default_idx = 0
sel_id = st.session_state.get("selected_thread_id")
if sel_id in thread_ids:
    default_idx = thread_ids.index(sel_id)

idx = st.selectbox(
    "Threads",
    options=list(range(len(threads))),
    index=default_idx if len(threads) > default_idx else 0,
    format_func=lambda i: f"{threads[i]['thread_id']} · labels:{','.join(threads[i].get('labels',[]))}"
)
thread = threads[idx]

# optional manual refresh button
refresh_col = st.columns(1)[0]
if refresh_col.button("🔄 Refresh thread view", use_container_width=True):
    st.session_state["selected_thread_id"] = thread["thread_id"]
    st.rerun()

left, right = st.columns([2, 1], gap="large")

with left:
    st.markdown(f"### Thread: {thread['thread_id']}")
    st.write(f"Participants: {', '.join(thread.get('participants', []))}")
    st.divider()
    st.markdown("#### Timeline")
    for msg in thread.get("messages", []):
        inbound = msg["from"] not in ("sales@company.com", "you@company.com")
        role = "Inbound" if inbound else "Outbound"
        with st.expander(f"{role} · {msg['from']} · {msg['ts']}"):
            st.write(msg["text"])

with right:
    st.markdown("### 🤖 LLM Suggestion")
    latest_inbound = None
    inbound_msgs = [
        m for m in thread.get("messages", [])
        if m.get("from") not in ("sales@company.com", "you@company.com") and not str(m.get("id","")) .startswith("draft-")
    ]
    if inbound_msgs:
        # pick the most recent by ts if available, else fallback to last in list
        try:
            latest_inbound = sorted(inbound_msgs, key=lambda x: x.get("ts",""))[-1]
        except Exception:
            latest_inbound = inbound_msgs[-1]

    if not latest_inbound:
        st.info("No inbound messages found in this thread.")
    else:
        pred = classify.classify_and_suggest(thread, latest_inbound)
        st.metric("Behavior", pred.get("behavior", "unknown"))
        st.progress(min(max(float(pred.get("confidence", 0)), 0), 1))
        st.caption(pred.get("rationale", ""))
        if pred.get("error"):
            st.error(f"LLM error: {pred['error']}")

        tags = pred.get("tags", [])
        if tags:
            st.markdown("**Suggested Tags:** " + ", ".join([f"`{t}`" for t in tags]))
        draft = pred.get("draft_reply", "")
        draft_box = st.text_area("Suggested draft (editable)", value=draft, height=220, key="draft_box_llm")

        c1, c2 = st.columns(2)
        if c1.button("✅ Apply tags + save draft"):
            actions.apply_tags_and_draft(thread, tags, st.session_state.get("draft_box_llm", draft))
            thread.setdefault("state", {})["last_behavior"] = pred.get("behavior")
            thread["state"]["last_confidence"] = pred.get("confidence")
            thread["state"]["last_decision"] = "accept"
            ingest.save_threads(DATA_DIR / "threads.json", threads)
            ingest.append_trace(DATA_DIR / "traces.jsonl", thread, pred, {"tags": tags}, "accept", st.session_state.get("draft_box_llm", draft))
            st.success("Tags applied and draft saved (not sent).")
            st.rerun()

        if c2.button("🗑️ Discard suggestion"):
            ingest.append_trace(DATA_DIR / "traces.jsonl", thread, pred, {"tags": tags}, "discard", st.session_state.get("draft_box_llm", draft))
            st.info("Suggestion discarded.")
            st.rerun()

st.divider()
st.subheader("Feedback")
fb = st.radio("Quality?", options=["—","👍","👎"], horizontal=True)
note = st.text_input("Optional note")
if st.button("Save Feedback"):
    ingest.save_feedback(DATA_DIR / "feedback.json", {
        "thread_id": thread["thread_id"],
        "behavior": thread.get("state", {}).get("last_behavior"),
        "vote": fb, "note": note
    })
    st.success("Feedback saved.")