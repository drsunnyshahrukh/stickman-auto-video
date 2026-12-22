import json
import os
import re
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

def main():
    api_key = os.environ["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=PROMPT,
    )

    text = response.text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE)
    plan = json.loads(text)

    os.makedirs("build", exist_ok=True)
    with open("build/plan.json", "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)

    print("Generated build/plan.json successfully.")

if __name__ == "__main__":
    main()
