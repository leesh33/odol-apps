import os, shutil
from PIL import Image

ROOT = "/workspace"
OUT = "/workspace/app-showcase-web/assets"
ICON = os.path.join(OUT, "icons")
SHOTS = os.path.join(OUT, "shots")
os.makedirs(ICON, exist_ok=True)

# 1) icons -> 256px png
icons = {
    "life-turn": f"{ROOT}/life-turn-app/assets/icon.png",
    "samguk": f"{ROOT}/samguk-app/assets/icon.png",
    "reelpin": f"{ROOT}/reelpin-app/assets/icon.png",
    "deoco": f"{ROOT}/deoco-app/assets/icon.png",
    "ggoripin": f"{ROOT}/app-showcase-web/assets/ggori-touch.png",
    "sokboine": f"{ROOT}/snack-xray-web/icon-512.png",
}
for slug, src in icons.items():
    im = Image.open(src).convert("RGBA")
    im = im.resize((256, 256), Image.LANCZOS)
    im.save(os.path.join(ICON, f"{slug}.png"), optimize=True)
    print("icon", slug, im.size)

# 2) screenshots -> webp
keep = ["life-turn", "samguk", "reelpin", "deoco", "takeone", "ggoripin-places", "sokboine"]
rawdir = "/workspace/showcase-raw-shots"
os.makedirs(rawdir, exist_ok=True)
for slug in keep:
    src = os.path.join(SHOTS, f"{slug}.png")
    im = Image.open(src).convert("RGB")
    dst_name = "ggoripin.webp" if slug == "ggoripin-places" else f"{slug}.webp"
    im.save(os.path.join(SHOTS, dst_name), "WEBP", quality=88, method=6)
    shutil.copy2(src, os.path.join(rawdir, f"{slug}.png"))
    print("shot", dst_name, im.size, os.path.getsize(os.path.join(SHOTS, dst_name)) // 1024, "KB")

# clean unused pngs in shots dir
for f in os.listdir(SHOTS):
    if f.endswith(".png"):
        os.remove(os.path.join(SHOTS, f))
print("shots dir:", sorted(os.listdir(SHOTS)))
