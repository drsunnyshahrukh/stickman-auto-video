import json
import os
import subprocess

def escape_drawtext(text):
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
    )

def main():
    os.makedirs("build/out", exist_ok=True)
    out_path = "build/out/stickman_video.mp4"

    hook = "You do not react to what just happened."
    subline = "You react to what it reminds you of."
    caption = "Sometimes the loudest reaction belongs to an older memory."

    plan_path = "build/plan.json"
    if os.path.exists(plan_path):
        with open(plan_path, "r", encoding="utf-8") as f:
            plan = json.load(f)
        hook = plan.get("hook") or hook
        subline = plan.get("subline") or subline
        caption = plan.get("caption") or caption

    vf = (
        f"drawtext=text='{escape_drawtext(hook)}':"
        "fontcolor=white:fontsize=26:box=1:boxcolor=black@0.65:boxborderw=10:"
        "x=(w-text_w)/2:y=36,"
        f"drawtext=text='{escape_drawtext(subline)}':"
        "fontcolor=white:fontsize=22:box=1:boxcolor=black@0.65:boxborderw=8:"
        "x=(w-text_w)/2:y=78,"
        f"drawtext=text='{escape_drawtext(caption)}':"
        "fontcolor=white:fontsize=20:box=1:boxcolor=black@0.72:boxborderw=10:"
        "x=(w-text_w)/2:y=h-76"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-framerate", "12",
        "-i", "build/frames/frame_%04d.png",
        "-vf", vf,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        out_path,
    ]
    subprocess.run(cmd, check=True)
    print(f"Saved {out_path}")

if __name__ == "__main__":
    main()
