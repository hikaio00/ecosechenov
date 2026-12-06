import json
import re
import shutil
from pathlib import Path

# Путь к распакованной папке Flora Incognita со скриншота
FLORA_DIR = Path.home() / "Downloads" / "Telegram Desktop" / "flora_incognita_2026-12-06T13_54_06"

# Если папки с датами лежат ещё на уровень глубже (например, в подпапке images), скрипт найдёт их сам
OUT_DIR = Path("images")
OUT_DIR.mkdir(exist_ok=True)

# Точное соответствие: ID точки в data.json -> имя папки в экспорте Flora Incognita
FOLDER_MAP = {
    "obs-izm-01":   "2026-09-21T06_38_06Z",
    "obs-izm-02":   "2026-09-21T06_39_55Z",
    "obs-izm-03":   "2026-09-21T10_51_35Z",
    "obs-izm-04":   "2026-09-21T10_59_44Z",
    "obs-izm-05":   "2026-09-21T11_00_06Z",
    "obs-izm-06":   "2026-09-21T11_05_17Z",
    "obs-izm-07":   "2026-09-21T11_05_40Z",
    "obs-izm-08":   "2026-09-21T11_06_21Z",
    "obs-izm-09":   "2026-09-21T11_06_38Z",
    "obs-izm-10":   "2026-09-21T11_06_53Z",
    "obs-izm-11":   "2026-09-21T11_07_23Z",
    "obs-izm-12":   "2026-09-21T11_09_11Z",
    "obs-izm-13":   "2026-09-21T11_09_55Z",
    "obs-izm-14":   "2026-09-21T11_10_30Z",
    "obs-izm-15":   "2026-09-21T11_11_54Z",
    "obs-izm-16":   "2026-09-21T11_14_35Z",
    "obs-izm-17":   "2026-09-21T11_15_09Z",
    "obs-izm-18":   "2026-09-21T11_15_25Z",
    "obs-izm-19":   "2026-09-21T11_17_42Z",
    "obs-izm-20":   "2026-09-21T11_18_22Z",
    "obs-izm-21":   "2026-09-21T11_18_57Z",
    "obs-frunz-01": "2025-08-27T12_09_32Z",
    "obs-frunz-02": "2024-05-01T11_38_18Z",
    "obs-frunz-03": "2024-05-01T11_37_52Z",
    "obs-mayak-01": "2025-07-05T10_38_56Z",
}

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

try:
    from PIL import Image, ImageOps
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Собираем индекс всех подпапок по имени
all_dirs = {p.name: p for p in FLORA_DIR.rglob("*") if p.is_dir()}

with open("data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

matched, missing = 0, []

for obs in data["observations"]:
    folder_name = FOLDER_MAP.get(obs["id"])
    if not folder_name:
        continue

    src_dir = all_dirs.get(folder_name)
    if not src_dir:
        missing.append((obs["id"], folder_name, "папка не найдена"))
        continue

    imgs = sorted(p for p in src_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMG_EXTS)
    if not imgs:
        missing.append((obs["id"], folder_name, "нет картинок внутри"))
        continue

    src_img = imgs[0]
    if HAS_PIL:
        dst_name = f"{obs['id']}.jpg"
        dst_path = OUT_DIR / dst_name
        with Image.open(src_img) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1200, 1200))
            im.save(dst_path, format="JPEG", quality=82, optimize=True)
    else:
        dst_name = f"{obs['id']}{src_img.suffix.lower()}"
        dst_path = OUT_DIR / dst_name
        shutil.copy2(src_img, dst_path)

    obs["photo"] = f"images/{dst_name}"
    matched += 1

# Сохраняем обновлённый data.json
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

# Обновляем встроенный DEFAULT_DATA в index.html (чтобы фото работали и локально без сервера)
html_path = Path("index.html")
if html_path.exists():
    html = html_path.read_text(encoding="utf-8")
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    new_html, n = re.subn(
        r"const DEFAULT_DATA = \{.*?\};",
        lambda _: f"const DEFAULT_DATA = {compact};",
        html,
        count=1,
        flags=re.S,
    )
    if n == 1:
        html_path.write_text(new_html, encoding="utf-8")
        print("index.html тоже обновлён.")

print(f"Готово! Привязано фото: {matched} из {len(FOLDER_MAP)} (сжатие Pillow: {'да' if HAS_PIL else 'нет'})")
if missing:
    print("Не найдены:")
    for item in missing:
        print(" ", item)
