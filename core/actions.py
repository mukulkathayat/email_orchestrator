from typing import Dict, Any, List
import datetime

def apply_tags_and_draft(thread: Dict[str, Any], tags: List[str], draft: str) -> None:
    # Apply tags (labels) and append a non-sent draft to timeline.
    labels = set(thread.get("labels", []))
    for t in tags or []:
        labels.add(t)
    thread["labels"] = sorted(labels)

    thread["messages"].append({
        "id": f"draft-{len(thread['messages'])+1}",
        "ts": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "from": "you@company.com",
        "text": f"[DRAFT NOT SENT]\n\n{draft}"
    })