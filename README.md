<p align="center">
  <img src="docs/logo.png" width="420" alt="Xenoblade Chronicles 3">
</p>

<h1 align="center">XC3-PC-PORT</h1>

<p align="center">
  <strong>Xenoblade Chronicles 3 — Switch 2 Edition (v3.0.0)</strong><br>
  Native static-recompilation PC port for <b>Linux x86_64</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Linux-AppImage%20x86__64-7b2ff7?style=for-the-badge&logo=linux&logoColor=white" alt="Linux AppImage">
  <img src="https://img.shields.io/badge/Windows-coming%20later-6b7280?style=for-the-badge&logo=windows&logoColor=white" alt="Windows: coming later">
</p>

---

## Important: you need your own copy of the game

> [!IMPORTANT]
> **No copy of the game is provided here.** This repository contains no ROMs, dumps, keys, `.nup`/`.nsp`/`.xci` files, game executables, textures, models, audio or video. Do not ask for them.
>
> **You must own a legal copy of *Xenoblade Chronicles 3 — Switch 2 Edition (v3.0.0)*** and dump it yourself from your own console. The installer works only on **your own** dump, locally on **your own** machine: it extracts the files, lifts the code and builds the executable there. If you do not own the game, this project is of no use to you.
>
> We do not support, help with or condone piracy. Do not ask for game files in the issues.

---

## About

This is a native **Linux x86_64** port of *Xenoblade Chronicles 3 — Switch 2 Edition (v3.0.0)*, built by statically recompiling the original ARM64 code to C++ on top of a custom Vulkan / SDL3 runtime. **Only Linux is supported for now**; Windows may come later.

## Features

| Category | Details |
| :--- | :--- |
| **Performance** | Native Vulkan, 4K output at 60 FPS, with **NVIDIA DLSS 4** (preset M) or **AMD FidelityFX FSR 3.1** upscaling (picked automatically for your GPU). |
| **Shaders** | 23,373 shaders translated to SPIR-V and validated, with a persistent pipeline cache. |
| **DLC** | The Expansion Pass content and *Future Redeemed* are extracted from your `.nup` and served as add-on content. |
| **In-game menu (`ESC`)** | Settings menu themed in violet and orange, with gamepad and mouse navigation and live settings. |
| **Mods and saves** | Mod manager (enable/disable, import) and save manager (backup, restore, import) in the launcher. |
| **Installer** | Portable `.AppImage` for Arch, CachyOS, Kubuntu, Ubuntu and Debian. Creates a desktop shortcut with the game's logo. |
| **Auto-updater** | The launcher checks **GitHub Releases** on start and updates in one click, keeping your `dump/`, `save/` and settings. |

---

## What is in this repository, and what is not

- **This repository:** installer, recompilation tools, scripts, configuration and artwork.
- **Not included:** shaders, translated game text, built binaries and anything else taken from the game.
- **AppImage builds ([Releases](https://github.com/leitoga/XC3-PC-PORT/releases/latest)):** `Xenoblade3-Switch2-Port-x86_64.AppImage` additionally bundles 23,373 shaders translated from the game, a Spanish retranslation of the game text (`Xenoblade 3 - Retraduccion Unburger ES`, built locally from your own dump), and NVIDIA's DLSS runtime. These extras are derived from the game and belong to its owners. They do not contain the game itself, and **you still need your own dump**.

The full runtime source is in `runtime-src/`. NVIDIA's DLSS SDK is not included in the repository.

## Install

1. Download `Xenoblade3-Switch2-Port-x86_64.AppImage` from [Releases](https://github.com/leitoga/XC3-PC-PORT/releases/latest), make it executable (`chmod +x Xenoblade3-Switch2-Port-x86_64.AppImage`) and run it.
2. Select **your own** `.nup` file or extracted dump folder, the install folder (default `~/Games/Xenoblade3-Switch2-Port`) and the game language, then click **Install**.
3. When the local build finishes, click **Play**.

> [!NOTE]
> In the Switch 2 Edition `.nup` the game's RomFS is shipped as add-on content `…3009`. The installer extracts it once into `dump/dlc/` and links `dump/romfs` to it, so it is not stored twice.

## Requirements

- **OS:** Linux x86_64 with a **Vulkan 1.3+** capable GPU (NVIDIA RTX recommended for DLSS 4; AMD and Intel use FSR 3.1).
- **During installation:** `clang++`, `lld`, `python3` (with `venv`) and an Internet connection for the lifter's Python packages. `ccache` is used if present.
- **Disk space:** about 40 GB free (extracted game and DLC, about 32 GB, plus the local build).
- **A legal copy of the game, dumped by you.**

MangoHud is turned off for the game because its Vulkan layer breaks the port's swapchain. Set `XC3_MANGOHUD=1` to try it anyway.

## Controls

- **In-game options:** `ESC`, or `Minus` + `Plus` on a gamepad.
- **Menu navigation:** left stick or D-Pad, `A`/`B`, mouse or keyboard.
- **Shortcuts:** `F10` toggles the FPS counter, `F11` or `Alt+Enter` toggles fullscreen, `F12` takes a screenshot.

---

## Repository layout

```text
XC3-PC-PORT/
├── installer/    # Graphical launcher (web UI + Python backend), .nup extractor and auto-updater
├── recomp/       # ARM64 -> C++ lifter
├── runtime-src/  # Vulkan / NVN / SDL3 runtime source
├── scripts/      # Lift, build and link scripts (Linux)
├── src/          # Game entry point (xc3_boot.cpp), game fixes and platform shims
├── sites/        # Recompilation site tables
├── tools/        # Shader cache and archive tools
└── run/          # Launcher script, configuration and menu assets
```

---

## Legal notice

This is an independent, unofficial project for interoperability and preservation purposes. It is **not affiliated with, endorsed by or sponsored by Nintendo or Monolith Soft**. *Xenoblade Chronicles* and all related names, logos and characters are trademarks or copyrighted works of their respective owners. The project logo is unofficial.

You are solely responsible for owning a legal copy of the game and for complying with the laws that apply to you.

## Credits and license

- Based on [weile10000/xc2-ns2-recomp](https://github.com/weile10000/xc2-ns2-recomp) and the projects listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Licensed under the **GNU GPL v3**, see [LICENSE](LICENSE). Some parts use other licenses, see the notices.
