import subprocess
import psutil

BALANCED_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"

# Non-essential background apps safe to report/suggest closing before Story Mode
HEAVY_BG_NAMES = {"chrome.exe", "msedge.exe", "discord.exe", "steamwebhelper.exe", "epicwebhelper.exe"}


def set_balanced_power_plan():
    try:
        subprocess.run(["powercfg", "/setactive", BALANCED_GUID], check=True, capture_output=True)
        print("[OK] Windows power plan switched to Balanced (reduces idle boost heat).")
    except Exception as e:
        print(f"[WARN] Could not switch power plan automatically: {e}")


def check_system_headroom():
    mem = psutil.virtual_memory()
    cpu_pct = psutil.cpu_percent(interval=1.0)
    print(f"[INFO] CPU Load: {cpu_pct}% | RAM Free: {mem.available / (1024**3):.2f} GB / {mem.total / (1024**3):.2f} GB")

    heavy_found = []
    for proc in psutil.process_iter(["name", "memory_info"]):
        try:
            name = (proc.info["name"] or "").lower()
            if name in HEAVY_BG_NAMES:
                mb = proc.info["memory_info"].rss / (1024 * 1024)
                heavy_found.append((name, mb))
        except Exception:
            continue

    if heavy_found:
        heavy_found.sort(key=lambda x: x[1], reverse=True)
        print("[TIP] Heavy background processes running:")
        for name, mb in heavy_found[:8]:
            print(f"  - {name}: {mb:.0f} MB")


if __name__ == "__main__":
    print("=== GTX-VRAM-Lite Thermal Guard ===")
    set_balanced_power_plan()
    check_system_headroom()
    print("\nRecommended GTA V Story Mode settings for GTX 1650 (4GB) + cool CPU:")
    print("  - Cap FPS to 30 or 45 (cuts CPU/GPU wattage)")
    print("  - Turn Population Density & Variety to Low")
    print("  - Turn Post FX, Grass Quality, and Shadows to Normal")
    input("\nPress Enter to exit...")
