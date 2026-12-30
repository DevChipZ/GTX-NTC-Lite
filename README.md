# GTX-VRAM-Lite

Selective VRAM ranker, RGB-tinted low-res environment texture swapper, and pre-launch thermal guard for single-player story-mode games.

## Contents
- `analyzer.py`: Scans extracted texture folders, skips UI/HUD/character/weapon keywords, ranks heavy VRAM offenders, backs up originals to `_vram_backup`, and supports `--rollback`.
- `thermal_guard.py`: Switches Windows to the Balanced power plan and reports CPU/RAM headroom and heavy background processes.
- `.github/workflows/build.yml`: Builds standalone Windows `.exe` artifacts via GitHub Actions.
- `requirements.txt`: Python dependencies for building and running the scripts.

## Usage (Offline Story Mode Only)
1. Upload this repository to GitHub (`main` branch) and download the `GTX-VRAM-Lite-Windows` artifact from **Actions**.
2. Export textures from a single-player mod workbench into a temporary folder.
3. Dry run: `GTX-VRAM-Analyzer.exe "<folder>" --dry-run`
4. Optimize: `GTX-VRAM-Analyzer.exe "<folder>" --min-dim 1024 --tile 128`
5. Rollback: `GTX-VRAM-Analyzer.exe "<folder>" --rollback`
