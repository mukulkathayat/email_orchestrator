from typing import Dict, Any

def update_after_decision(thread: Dict[str, Any], pred: Dict[str, Any], decision: str) -> None:
    st = thread.setdefault("state", {})
    st["last_behavior"] = pred.get("behavior")
    st["last_confidence"] = pred.get("confidence")
    st["last_decision"] = decision