import json
import os
import re
import time
from google import genai

PROMPT = """
Create a 3-scene 3D stickman short animation plan.
Return ONLY valid JSON matching this schema:
{
  "title": "string",
  "scenes": [
    {
      "name": "wave",
      "duration_sec": 2,
      "narration": "A stickman waves hello.",
      "arm_angle_deg": 65
    }
  ]
}
Use allowed scene names from: ["wave", "jump", "idle"].
"""

FALLBACK_PLAN = {
    "title": "Stickman Quick Demo",
    "scenes": [
        {"name": "wave", "duration_sec": 2, "narration": "Hello!", "arm_angle_deg": 65},
        {"name": "jump", "duration_sec": 2, "narration": "Jump!", "arm_angle_deg": 45},
        {"name": "idle", "duration_sec": 2, "narration": "Done.", "arm_angle_deg": 20},
    ],
}

def main():
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)

    models = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
    plan = None

    for model_name in models:
        for attempt in range(1, 5):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=PROMPT,
                )
                text = (response.text or "").strip()
                text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE)
                plan = json.loads(text)
                print(f"Generated plan using {model_name} on attempt {attempt}.")
                break
            except Exception as exc:
                msg = str(exc)
                print(f"Attempt {attempt} with {model_name} failed: {msg}")
                if "503" in msg or "UNAVAILABLE" in msg or "429" in msg:
                    time.sleep(attempt * 5)
                else:
                    break
        if plan is not None:
            break

    if plan is None:
        print("Gemini busy after retries; using fallback plan.")
        plan = FALLBACK_PLAN

    os.makedirs("build", exist_ok=True)
    with open("build/plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)

    print("Generated build/plan.json successfully.")

if __name__ == "__main__":
    main()
