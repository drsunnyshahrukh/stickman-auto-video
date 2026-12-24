import json
import os
import re
import time
from google import genai

PROMPT = """
Write a short psychology reflection for a monochrome silhouette video.
Return ONLY valid JSON matching this schema:
{
  "hook": "You do not react to what just happened.",
  "subline": "You react to what it reminds you of.",
  "caption": "When a small comment hits too deep, check what old memory just woke up.",
  "scenes": [
    {"name": "loom", "duration_sec": 3, "shadow_scale": 2.4},
    {"name": "confront", "duration_sec": 3, "shadow_scale": 2.9}
  ]
}
Keep hook and subline under 10 words each.
"""

FALLBACK_PLAN = {
    "hook": "You do not react to what just happened.",
    "subline": "You react to what it reminds you of.",
    "caption": "Sometimes the loudest reaction belongs to an older memory.",
    "scenes": [
        {"name": "loom", "duration_sec": 3, "shadow_scale": 2.4},
        {"name": "confront", "duration_sec": 3, "shadow_scale": 2.9},
    ],
}

def main():
    api_key = os.environ.get("GEMINI_API_KEY", "")
    plan = None

    if api_key:
        client = genai.Client(api_key=api_key)
        for model_name in ["gemini-3.5-flash-lite", "gemini-2.5-flash"]:
            for attempt in range(1, 4):
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=PROMPT,
                    )
                    text = (response.text or "").strip()
                    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE)
                    parsed = json.loads(text)
                    if "scenes" in parsed and parsed["scenes"]:
                        plan = parsed
                        break
                except Exception as exc:
                    msg = str(exc)
                    print(f"Attempt {attempt} ({model_name}) failed: {msg}")
                    if "503" in msg or "UNAVAILABLE" in msg or "429" in msg:
                        time.sleep(attempt * 4)
                    else:
                        break
            if plan is not None:
                break

    if plan is None:
        plan = FALLBACK_PLAN

    os.makedirs("build", exist_ok=True)
    with open("build/plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)

    print("Saved build/plan.json")

if __name__ == "__main__":
    main()
