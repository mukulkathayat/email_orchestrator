import json
from pathlib import Path
from typing import List, Dict, Any

def load_threads(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        # initialize with a couple sample threads
        sample = [
            {
              "thread_id": "T-1001",
              "participants": ["manager@grandhotel.com", "sales@company.com"],
              "labels": ["campaign:Q3-hotels"],
              "meta": {"hotel": "Grand Hotel"},
              "messages": [
                {"id": "m1", "ts": "2025-09-10T09:02:00Z", "from": "sales@company.com",
                 "text": "Subject: Special group rates\nHi team,\nWe'd love to partner with Grand Hotel for Q4 groups..."},
                {"id": "m2", "ts": "2025-09-11T11:34:00Z", "from": "manager@grandhotel.com",
                 "text": "Thanks. Can we discuss the price? Do you offer any discount for 50+ rooms?"}
              ],
              "state": {}
            }
        ]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(sample, indent=2), encoding="utf-8")
        (path.parent / "feedback.json").write_text("[]", encoding="utf-8")
        (path.parent / "traces.jsonl").write_text("", encoding="utf-8")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def save_threads(path: Path, threads: List[Dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(threads, f, indent=2, ensure_ascii=False)

def append_trace(path: Path, thread: Dict[str, Any], pred: Dict[str, Any], proposal, decision: str, draft: str) -> None:
    rec = {
        "thread_id": thread["thread_id"],
        "pred": pred,
        "proposal": proposal,
        "decision": decision,
        "draft": draft
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def save_feedback(path: Path, record: Dict[str, Any]) -> None:
    arr = []
    if path.exists():
        try:
            arr = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            arr = []
    arr.append(record)
    path.write_text(json.dumps(arr, indent=2, ensure_ascii=False), encoding="utf-8")