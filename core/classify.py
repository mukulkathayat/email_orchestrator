import os
import json
import re
from typing import Dict, Any
from langsmith.run_trees import RunTree

# Auto-detect Azure vs OpenAI
use_azure = bool(os.getenv("AZURE_OPENAI_API_KEY"))

if use_azure:
    from openai import AzureOpenAI
    client = AzureOpenAI(
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    )
    model_name = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1")

    # Determine if Azure API version supports Responses API (>= 2025-03-01-preview)
    _ver = os.getenv("AZURE_OPENAI_API_VERSION", "")
    _m = re.match(r"(\d{4})-(\d{2})-(\d{2})", _ver)
    _supports_responses = False
    if _m:
        _supports_responses = (int(_m.group(1)), int(_m.group(2)), int(_m.group(3))) >= (2025, 3, 1)

else:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    model_name = os.getenv("OPENAI_MODEL", "o3-mini")
    _supports_responses = True
    
# Use OpenAI Responses API by default (better for o-series)
USE_RESPONSES_API = os.getenv("USE_OPENAI_RESPONSES_API", "1") not in ("0", "false", "False")
# If using Azure and the API version doesn't support Responses, force Chat Completions
if use_azure and not _supports_responses:
    USE_RESPONSES_API = False

def _build_prompt(thread: Dict[str, Any], latest_inbound: Dict[str, Any]) -> str:
    # Compact, recent context
    lines = []
    for m in thread.get("messages", [])[-8:]:
        who = "INBOUND" if m["from"] not in ("sales@company.com", "you@company.com") else "OUTBOUND"
        ts = m.get("ts", "")
        lines.append(f"{ts} | {who} | {m['from']}: {m['text']}")
    convo = "\n".join(lines)
    latest = latest_inbound.get("text", "")
    return f"""You are an assistant that classifies an inbound email and suggests tags + a reply.

Return STRICT JSON with keys:
- behavior: one of ["confirmation","objection","price_negotiation","escalation","new_information","follow_up_needed","out_of_office","unsubscribe","redirect_contact","add_teammate","pause_reminders","unknown"]
- tags: array of short strings (lowercase, hyphenated), e.g., ["needs-review","pricing"]
- draft_reply: a short, friendly, professional email reply (plain text, no HTML), tailored to the latest inbound message and thread context
- confidence: float 0..1
- rationale: one concise sentence

Thread (recent messages):
{convo}

Latest inbound to classify:
\"\"\"{latest}\"\"\"
"""

def _parse_json_like(txt: str) -> Dict[str, Any]:
    txt = txt.strip()
    if txt.startswith("```"):
        # handle ```json\n...\n```
        txt = txt.strip("`")
        if "\n" in txt:
            txt = "\n".join(txt.split("\n")[1:])
    try:
        return json.loads(txt)
    except Exception:
        import re
        m = re.search(r"\{.*\}", txt, flags=re.S)
        if m:
            return json.loads(m.group(0))
        raise

def classify_and_suggest(thread: Dict[str, Any], latest_inbound: Dict[str, Any]) -> Dict[str, Any]:
    prompt = _build_prompt(thread, latest_inbound)

    run = RunTree(
        name="classify_and_suggest",
        inputs={"prompt": prompt},
        project_name=os.getenv("LANGSMITH_PROJECT", "Email Behavior Orchestrator"),
        tags=[model_name, "classification", "suggest-reply", ("responses" if USE_RESPONSES_API else "chat")]
    )

    try:

        if USE_RESPONSES_API:
            resp = client.responses.create(
                model=model_name,
                reasoning={"effort": "medium"},
                temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.2")),
                max_output_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "700")),
                input=prompt,
            )
            try:
                out_text = resp.output_text
            except Exception:
                out_text = json.dumps(resp.dict(), ensure_ascii=False)
        else:
            chat = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You output only JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=float(os.getenv("OPENAI_TEMPERATURE", "0.2")),
                max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", "700")),
            )
            out_text = chat.choices[0].message.content

        parsed = _parse_json_like(out_text)

        # Minimal defaults
        parsed.setdefault("behavior", "unknown")
        parsed.setdefault("tags", [])
        parsed.setdefault("draft_reply", "Thanks for your email. Could you share a bit more context?")
        parsed.setdefault("confidence", 0.5)
        parsed.setdefault("rationale", "LLM defaulted fields.")

        run.end(outputs=parsed)
        return parsed

    except Exception as e:
        run.end(error=str(e))
        return {
            "behavior": "unknown",
            "tags": ["needs-review"],
            "draft_reply": "Thanks for your email. Could you share a bit more context so we can help faster?",
            "confidence": 0.3,
            "rationale": f"Fallback due to error: {e}"
        }