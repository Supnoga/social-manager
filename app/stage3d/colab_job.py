"""Beží na grafike Google Colab (volá app/cloud3d.py). PLAN = {"todo": [čísla snímok], "part": n}: pripraví Blender, vykreslí snímky a zabalí ich."""
import glob
import json
import os
import re
import subprocess
import tarfile
import time

C = os.environ.get("SM3D_DIR", "/content/sm3d")
NV, PY = C + "/nv", C + "/v/bin/python"


def sh(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=True, **k).stdout


def setup():
    """Blender (bpy) a ovládač NVIDIA pre kreslenie bez obrazovky: Colab má len výpočtovú časť, preto sa z oficiálneho balíka tej istej verzie len rozbalia knižnice."""
    if os.path.exists(C + "/ok"):
        return
    ver = sh("nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader").split()[0]
    if not re.fullmatch(r"[\d.]+", ver):
        raise SystemExit("neznámy ovládač")
    run = C + "/nv.run"
    sh("curl", "-fsSL", "--retry", "3", "-o", run, f"https://us.download.nvidia.com/tesla/{ver}/NVIDIA-Linux-x86_64-{ver}.run")
    sh("sh", run, "-x", "--target", NV)
    sh("ldconfig", "-n", NV)
    with open(NV + "/10_nvidia.json", "w") as f:
        json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libEGL_nvidia.so.0"}}, f)
    sh("pip", "install", "-q", "uv")
    sh("uv", "venv", "-q", "--python", "3.13", C + "/v")
    sh("uv", "pip", "install", "-q", "--python", PY, "bpy==5.3.1", "numpy")
    open(C + "/ok", "w").close()


def main(plan):
    t = time.time()
    setup()
    print("SETUP", round(time.time() - t), flush=True)
    env = dict(os.environ, LD_LIBRARY_PATH=NV + ":/usr/lib64-nvidia", __EGL_VENDOR_LIBRARY_FILENAMES=NV + "/10_nvidia.json")
    out, todo = C + "/snimky", plan["todo"]
    t = time.time()
    p = subprocess.Popen([PY, "-u", "-W", "ignore", C + "/stage.py", C + "/film.json", "frames", f"{todo[0]}:{todo[-1] + 1}", out],
                         env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="ignore")
    slow = n = 0
    for line in p.stdout:
        m = re.match(r"F (\d+) ([\d.]+)", line)
        if not m:
            continue
        n += 1
        slow = slow + 1 if float(m[2]) > 6 else 0
        if n % 20 == 1:
            print("F", m[1], m[2], flush=True)
        if slow >= 6:   # kreslí procesor namiesto grafiky: nemá zmysel pokračovať
            p.kill()
            raise SystemExit("grafika nekreslí")
    if p.wait():
        raise SystemExit("Blender skončil s chybou")
    with tarfile.open(f"{C}/cast{plan['part']}.tar", "w") as a:
        for i in todo:
            a.add(f"{out}/f{i:04d}.jpg", f"f{i:04d}.jpg")
    for f in glob.glob(out + "/*.jpg"):
        os.remove(f)
    print("DONE", plan["part"], round(time.time() - t), flush=True)
