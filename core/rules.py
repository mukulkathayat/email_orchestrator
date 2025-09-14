from pathlib import Path
from typing import Dict, Any, List
import yaml

def load_rules(path: Path) -> Dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))

def propose_actions(pred: Dict[str, Any], rule_map: Dict[str, Any]) -> List[str]:
    beh = pred["behavior"]
    rules = rule_map.get("rules", {})
    actions = rules.get(beh, [])
    # ensure list of normalized "action:value" strings
    normalized = []
    for it in actions:
        if isinstance(it, str):
            normalized.append(it)
        elif isinstance(it, dict):
            for k,v in it.items():
                normalized.append(f"{k}:{v}")
    return normalized
