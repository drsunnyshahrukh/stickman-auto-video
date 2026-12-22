import os
import subprocess

def main():
    os.makedirs("build/out", exist_ok=True)
    out_path = "build/out/stickman_video.mp4"
    cmd = [
        "ffmpeg", "-y", "-framerate", "12",
        "-i", "build/frames/frame_%04d.png",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out_path,
    ]
    subprocess.run(cmd, check=True)
    print(f"Saved {out_path}")

if __name__ == "__main__":
    main()
