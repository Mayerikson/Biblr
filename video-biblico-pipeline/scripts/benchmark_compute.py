"""Opt-in synthetic CPU encoding benchmark; no network or persistent media."""
import argparse
import json
import platform
import re
import shutil
import subprocess
import time

FILTER = "eq=brightness=0.03:contrast=1.1:saturation=1.2,zoompan=z='1.05+0.001*on':d=1:s=1920x1080:fps=24,vignette"
CASES = (("full_hd", "1920x1080", None), ("4k", "3840x2160", None),
         ("composition", "1920x1080", FILTER))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps({"status": "NOT_RUN", "cases": [c[0] for c in CASES]}))
        return
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("FFmpeg unavailable; no installation attempted")
    version = subprocess.check_output([ffmpeg, "-version"], text=True, timeout=10).splitlines()[0]
    results = []
    for name, size, filters in CASES:
        cmd = [ffmpeg, "-hide_banner", "-nostdin", "-benchmark", "-f", "lavfi",
               "-i", f"testsrc2=size={size}:rate=24"]
        if filters:
            cmd += ["-vf", filters]
        cmd += ["-t", "10", "-c:v", "libx264", "-preset", "medium", "-f", "null", "-"]
        start = time.monotonic()
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        elapsed = time.monotonic() - start
        frames = re.findall(r"frame=\s*(\d+)", run.stderr)
        timing = re.search(r"rtime=([0-9.]+)s", run.stderr)
        rss = re.search(r"maxrss=(\d+)KiB", run.stderr)
        passed = run.returncode == 0 and bool(frames) and int(frames[-1]) == 240 and bool(timing)
        results.append({"case": name, "status": "PASS" if passed else "FAIL",
                        "frames": int(frames[-1]) if frames else None,
                        "rtime_s": float(timing[1]) if timing else None,
                        "wall_s": elapsed, "maxrss_kib": int(rss[1]) if rss else None})
        if not passed:
            break
    print(json.dumps({"platform": platform.system(), "ffmpeg": version, "results": results}, indent=2))
    if len(results) != len(CASES) or any(r["status"] != "PASS" for r in results):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
