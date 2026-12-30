import json
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageStat

# Assets matching these keywords are skipped so faces, HUD, text, and weapons stay sharp
EXCLUDE_KEYWORDS = {
    "ui", "hud", "font", "minimap", "radar", "icon", "menu", "loading",
    "head", "face", "eye", "hair", "skin", "ped", "player", "weapon",
    "gun", "reticle", "crosshair", "decal", "sign", "plate", "subtitle"
}

IMAGE_EXTS = {".dds", ".png", ".tga", ".bmp", ".jpg"}


def estimate_vram_bytes(width: int, height: int, mode: str) -> int:
    # Approximate uncompressed GPU footprint including mipmap chain (~1.33x)
    channels = 4 if "A" in mode else 3
    base = width * height * channels
    return int(base * 1.33)


def is_excluded(file_path: Path) -> bool:
    lower = str(file_path).lower()
    return any(key in lower for key in EXCLUDE_KEYWORDS)


def extract_dominant_rgb(img: Image.Image) -> tuple[int, int, int]:
    small = img.convert("RGB").resize((16, 16), Image.Resampling.BILINEAR)
    stat = ImageStat.Stat(small)
    return tuple(int(c) for c in stat.mean)


def make_tinted_lowres_tile(rgb: tuple[int, int, int], size: int = 128) -> Image.Image:
    # Generates a lightweight tinted base tile (matching average color/luma)
    return Image.new("RGB", (size, size), rgb)


def scan_and_optimize(target_dir: str, min_dim: int = 1024, tile_size: int = 128, dry_run: bool = False):
    root = Path(target_dir).resolve()
    backup_dir = root / "_vram_backup"
    manifest_path = root / "_vram_manifest.json"

    candidates = []
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            continue
        if "_vram_backup" in p.parts or is_excluded(p):
            continue
        try:
            with Image.open(p) as img:
                w, h = img.size
                if max(w, h) < min_dim:
                    continue
                est_bytes = estimate_vram_bytes(w, h, img.mode)
                candidates.append({
                    "path": str(p),
                    "rel": str(p.relative_to(root)),
                    "width": w,
                    "height": h,
                    "mode": img.mode,
                    "est_vram_mb": round(est_bytes / (1024 * 1024), 2),
                })
        except Exception:
            continue

    candidates.sort(key=lambda x: x["est_vram_mb"], reverse=True)
    total_before = sum(c["est_vram_mb"] for c in candidates)
    print(f"Found {len(candidates)} heavy environment textures (~{total_before:.1f} MB est. VRAM).")

    if dry_run:
        for c in candidates[:15]:
            print(f"  [DRY RUN] {c['rel']} ({c['width']}x{c['height']}, ~{c['est_vram_mb']} MB)")
        return

    manifest = {"backup_dir": str(backup_dir), "replaced": []}
    backup_dir.mkdir(parents=True, exist_ok=True)

    for c in candidates:
        src = Path(c["path"])
        bak = backup_dir / c["rel"]
        bak.parent.mkdir(parents=True, exist_ok=True)

        try:
            if not bak.exists():
                shutil.copy2(src, bak)

            with Image.open(src) as img:
                avg_rgb = extract_dominant_rgb(img)
                low_tile = make_tinted_lowres_tile(avg_rgb, size=tile_size)
                if "A" in img.mode:
                    alpha = img.convert("RGBA").split()[3].resize((tile_size, tile_size))
                    low_tile = low_tile.convert("RGBA")
                    low_tile.putalpha(alpha)

                save_format = "PNG" if src.suffix.lower() == ".dds" else None
                out_path = src.with_suffix(".png") if save_format == "PNG" else src
                low_tile.save(out_path, format=save_format)

                manifest["replaced"].append({
                    **c,
                    "avg_rgb": avg_rgb,
                    "new_size": f"{tile_size}x{tile_size}",
                    "output_file": str(out_path.relative_to(root)),
                })
        except Exception as e:
            print(f"  [SKIP] {c['rel']}: {e}")

    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Done. Replaced {len(manifest['replaced'])} textures.")
    print(f"Manifest saved to: {manifest_path}")
    print(f"Originals backed up in: {backup_dir}")


def rollback(target_dir: str):
    root = Path(target_dir).resolve()
    manifest_path = root / "_vram_manifest.json"
    if not manifest_path.exists():
        print("No _vram_manifest.json found.")
        return
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    backup_dir = Path(manifest["backup_dir"])
    restored = 0
    for item in manifest.get("replaced", []):
        bak = backup_dir / item["rel"]
        orig = root / item["rel"]
        if bak.exists():
            shutil.copy2(bak, orig)
            restored += 1
    print(f"Restored {restored} original textures.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python analyzer.py <textures_folder> [--dry-run] [--min-dim 1024] [--tile 128]")
        print("  python analyzer.py <textures_folder> --rollback")
        sys.exit(1)

    folder = sys.argv[1]
    if "--rollback" in sys.argv:
        rollback(folder)
    else:
        dry = "--dry-run" in sys.argv
        min_d = int(sys.argv[sys.argv.index("--min-dim") + 1]) if "--min-dim" in sys.argv else 1024
        tile = int(sys.argv[sys.argv.index("--tile") + 1]) if "--tile" in sys.argv else 128
        scan_and_optimize(folder, min_dim=min_d, tile_size=tile, dry_run=dry)
