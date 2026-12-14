<div align="center">

# 🎛️ SONIQ MAX PRO

### *Enterprise-Grade Psychoacoustic Audio Processing & Real-Time Windows Sound Optimization*
### *Developed by Rajkumar Patil*

[![Author: Rajkumar Patil](https://img.shields.io/badge/Author-Rajkumar%20Patil-0078D6?style=for-the-badge&logo=github)](https://github.com/Rajkumsr)
[![Platform: Windows 10 / 11 (64-bit)](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011%20(x64)-0078D6?style=for-the-badge&logo=windows)](https://github.com/Rajkumsr/Soniq-Max)
[![Python: 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![C++: 17](https://img.shields.io/badge/C%2B%2B-17-00599C?style=for-the-badge&logo=c%2B%2B&logoColor=white)](https://isocpp.org/)
[![VST: 2.4 (64-bit)](https://img.shields.io/badge/VST-2.4%20(x64)-FF6F00?style=for-the-badge)](https://equalizerapo.com/)
[![Python Tests: 59 Passing](https://img.shields.io/badge/pytest-59%20passed-2EA44F?style=for-the-badge&logo=pytest&logoColor=white)](https://pytest.org/)
[![Native C++ Tests: 28 Passing](https://img.shields.io/badge/native%20tests-28%20passed-0078D6?style=for-the-badge)](https://github.com/Rajkumsr/Soniq-Max)
[![Release: v2.5.0](https://img.shields.io/badge/release-v2.5.0-0078D6?style=for-the-badge&logo=github)](https://github.com/Rajkumsr/Soniq-Max/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue?style=for-the-badge)](LICENSE)

<br/>

**SONIQ MAX PRO** is an open-source, system-wide audio enhancement suite and control plane for [Equalizer APO](https://sourceforge.net/projects/equalizerapo/) and direct Windows audio streams. It operates around a **custom-compiled, native 64-bit C++ Psychoacoustic DSP Engine (`SoniqVSTPlugin.dll`)** that acts as the **Single Source of Truth (SSOT)** for all audio processing, executing directly inside the Windows Audio Processing Object pipeline (`audiodg.exe`) with **sub-millisecond latency** ($12.65\text{ }\mu\text{s}$ callback time).

[Showcase](#-application-interface--live-showcase) • [Quickstart](#-quickstart) • [Architecture](#-system-architecture) • [OEM Coexistence](#-3-oem-audio--windows-device-effects-coexistence) • [Equalizer APO Setup](#-equalizer-apo-configuration) • [Building from Source](#-building-the-vst-from-source) • [Test Suite](#-automated-testing)

---

</div>

## 📸 Application Interface & Live Showcase

| **Audio Suite Dashboard** | **10-Band Graphic Equalizer** |
| :---: | :---: |
| [![Audio Dashboard](Proof/Screenshot%202026-11-25%20222028.png)](Proof/Screenshot%202026-11-25%20222028.png) | [![10-Band Graphic Equalizer](Proof/Screenshot%202026-11-25%20222125.png)](Proof/Screenshot%202026-11-25%20222125.png) |
| *Streamlined core presets (`Music`, `Movie`, `Gaming`) centered in the dashboard alongside custom presets, stereo widener, dynamic bass exciter, dialogue clarity, and lookahead peak limiter.* | *Studio-grade 10-band parametric EQ biquad filters (32 Hz – 16 kHz) with one-click presets and real-time gain ramping.* |

| **Soniq Sense Auto-Adaptation** | **Audio Pipeline & VST Engine** |
| :---: | :---: |
| [![Soniq Sense Auto-Adaptation](Proof/Screenshot%202026-11-25%20222150.png)](Proof/Screenshot%202026-11-25%20222150.png) | [![Settings & System Audio Pipeline](Proof/Screenshot%202026-11-25%20222213.png)](Proof/Screenshot%202026-11-25%20222213.png) |
| *Real-time WASAPI endpoint & Windows Device Effects detection, native 48 kHz content analysis, and configurable preset assignments.* | *Native 64-bit VST 2.4 driver integration (`SoniqVSTPlugin.dll`), OEM yield controls, startup options, and global Win32 system hotkeys.* |

---

## 📌 Executive Summary

Modern PC audio systems—especially laptop speakers, budget monitors, and consumer headphones—suffer from severe physical limitations:
* Small drivers physically cannot reproduce sub-bass (<100 Hz), resulting in speaker distortion and cone rattling when conventional EQ is applied.
* Dialogue in movies, streams, and calls is frequently overwhelmed by background music or SFX.
* Narrow physical speaker placement collapses the stereo soundstage.
* Static EQ configurations clip aggressively during loud transients unless output gain is severely reduced.

**SONIQ MAX PRO solves this at the Windows Audio Driver layer.** The native C++ VST engine owns 100% of the audio enhancement pipeline: 10-band parametric equalization, headroom preamp scaling, harmonic bass excitation, vocal clarity formant tracking, center-preserving spatial widening, and a genuine 4 ms lookahead brickwall peak limiter. Equalizer APO acts purely as the host pipe, eliminating all duplicate filtering and phase smear.

---

## ⚡ Key Architectural Features

### 🎛️ 1. Native 64-Bit C++ VST 2.4 Engine (`SoniqVSTPlugin.dll`)
Engineered with the decoupled pure C++17 **SoniqAther DSP Engine** (`vst/src/SoniqAther.hpp`) and compiled with `-O3 -static` optimizations:
* **10-Band Parametric Equalizer:** Native IIR biquad peaking filters (32 Hz, 64 Hz, 125 Hz, 250 Hz, 500 Hz, 1 kHz, 2 kHz, 4 kHz, 8 kHz, 16 kHz) with smooth parameter transitions and exact gain accuracy ($\pm 12\text{ dB}$).
* **Headroom Preamp Stage:** Ramped linear gain management ($10^{\text{Preamp}_{\text{dB}}/20}$) pulls digital levels down before boosting EQ, eliminating digital clipping.
* **Harmonic Bass Exciter (The Missing Fundamental):** Low-pass fundamental extraction (<130 Hz), 28 Hz subsonic protection, symmetrical 2nd-order ($s^2$ with 25 Hz DC blocker) and 3rd-order ($\tanh(2s) - 0.5s$) harmonic generation, and a dynamic wet/dry blend law.
* **Vocal Clarity & Presence Network:** Triple-stage formant network: $+5.5\text{ dB}$ formant boost at **2.9 kHz**, adaptive high-shelf de-esser at **7.5 kHz**, and a **300 Hz** lower-mid notch to eliminate boxiness.
* **Center-Preserving Mid/Side Spatializer:** Converts $L/R \to M/S$, expanding only the side stereo content while keeping dialogue and center images 100% intact (verified $100\%$ mono compatible with $< 6 \times 10^{-8}$ delta). Includes optional **HRTF Binaural** headphone soundstage with Interaural Time Differences (ITD) and head-shadow filtering.
* **True Lookahead Peak Limiter:** Preallocated $1024$-sample ($4\text{ ms}$) circular ring buffer with linked stereo peak detection, $1.0\text{ ms}$ attack, $60\text{ ms}$ release, and a hard $-0.2\text{ dBFS}$ ceiling ($0.9772$). Automatically yields when Windows Device Default Effects manage speaker limiting unless Direct Engine or fallback mode is active.
* **Sample-Rate-Aware Smoothing:** $30\text{ ms}$ one-pole parameter smoothers eliminate clicks, pops, and zipper noise during profile switches.
* **Zero Allocation in Audio Loop:** Preallocated circular limiter buffers and fixed `512`-frame interleaved scratch buffers (`SCRATCH_CHUNK_FRAMES` in `processInterleaved`, exported via `Soniq_EffectProcessInterleaved`) ensure zero `new[]`, `malloc`, or locks on the real-time audio path.

### 🧠 2. Soniq Sense Auto-Adaptation Engine (Native 48 kHz, Zero NumPy)
* Low-overhead background monitoring of active Windows WASAPI audio sessions and foreground processes.
* **3 Streamlined Built-In Presets + Custom Profiles:** Ships with **Music**, **Movie**, and **Gaming** centered in the Audio dashboard (legacy `voice` / `voice_meeting` configs migrate automatically to **Movie**). Soniq Sense assigns presets across **Games**, **Music playback**, **Speech / calls**, and **Other detected audio**.
* **Native Hz Acoustic Classifier (No 16 kHz Downsampling):** Browser audio fallback uses `LightweightDspClassifier` running directly on **native 48 kHz stereo** windows via `array('f')` and zero-copy `_AudioWindow` views (`memoryview` / `ctypes` in Direct Bridge) — eliminating NumPy and boxed Python list allocations while preserving full >5 kHz spectral detail.
* **Developer & Productivity Whitelisting:** Process trees such as VS Code (`Code.exe`), Visual Studio (`devenv.exe`), Windows Terminal, PowerShell, and Windows Settings (`SystemSettings.exe`) are explicitly whitelisted to prevent false profile interruptions while working.
* **Hysteresis & Anti-Flapping:** Dual-cycle debounce (600 ms) plus speech-in-music hysteresis guarantees that song pauses, tab switching, or brief vocal intros do not trigger jarring profile fluctuations.

### 🛡️ 3. OEM Audio & Windows Device Effects Coexistence
* **Automatic Windows Device Effects Detection:** Reads Core Audio `FxProperties` (`DeviceEffectsActive`) to tell whether Windows / OEM audio APOs are actively running on the current output endpoint.
  * When **Device Effects = ON** on speakers, Soniq Max bypasses redundant 65 Hz speaker protection and limiting to avoid double-processing.
  * When **Device Effects = OFF** (or **Direct Engine** is active) on speakers, Soniq Max automatically engages its **65 Hz high-pass fallback** and lookahead limiter — with a one-click **External Subwoofer** bypass shown only when fallback HPF is active.
* **Realtek OmniSound / Voice EXP Auto-Yield vs. USB Home Theater:** Distinguishes **Realtek OmniSound / Voice EXP** from non-colliding **USB-C Home Theater** APO effects. When Realtek OmniSound / Voice EXP is active (and `auto_yield_oem_effects` is enabled), Soniq Max temporarily pauses Stereo Width and Dialogue Clarity (`ClarityEnable=0`, `SpatialEnable=0`) while keeping Bass Boost and the 10-band EQ active.

### 🎨 4. Enterprise Windows 11 Desktop Client & Memory Optimization
* **Fluent Dark Roast UI:** Engineered with CustomTkinter, DWM Mica/Acrylic glass styling, and live Windows registry accent-color synchronization.
* **10-Band Interactive Graphic Equalizer:** High-precision vertical sliders (-12 to +12 dB) with preset curves (Flat, Bass Punch, Vocal Clear, Rock V-Curve, Cinema, Gaming).
* **Dual-Engine Architecture:** Choose between **Equalizer APO Mode** (zero latency system-wide via APO) or **Direct Soniq Engine** (pure Python `ctypes` + `memoryview` pipeline streaming through `Soniq_EffectProcessInterleaved`).
* **Low-Footprint Tray Mode:** Launching minimized (`--minimized`) defers building secondary tabs (`Equalizer`, `Soniq Sense`, `Settings`) until window restore, flushes Windows working set on tray hide, caches `psutil.sensors_battery()` checks every `10s`, and evicts PID caches incrementally.
* **Global Win32 Hotkeys:** System-wide shortcuts (`Ctrl+Alt+B` master bypass, `Ctrl+Alt+N` night mode, `Ctrl+Alt+S` show/restore from tray, and `Ctrl+Alt+1..3` for presets `Music`, `Movie`, `Gaming`).

---

## 🏗️ System Architecture

```text
┌────────────────────────────────────────────────────────────────────────┐
│                   Windows System Audio Pipeline                        │
│          (Spotify • YouTube • Games • VLC • Discord • System)          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│            Windows Audio Engine (audiodg.exe) + Equalizer APO          │
│                                                                        │
│   ┌────────────────────────────────────────────────────────────────┐   │
│   │ 1. Master Config Include (SONIQ_MAX_Config.txt)                │   │
│   └───────────────────────────────┬────────────────────────────────┘   │
│                                   │                                    │
│   ┌───────────────────────────────▼────────────────────────────────┐   │
│   │ 2. Equalizer APO Host Layer (Zero Duplicate Filtering)         │   │
│   └───────────────────────────────┬────────────────────────────────┘   │
│                                   │                                    │
│   ┌───────────────────────────────▼────────────────────────────────┐   │
│   │ 3. SoniqVSTPlugin.dll (Single Source of Truth 64-Bit VST 2.4)  │   │
│   │    ├── ① Headroom Preamp Stage (db-to-linear smooth ramping)   │   │
│   │    ├── ② 65 Hz Subsonic Highpass (Laptop Speaker Protection)   │   │
│   │    ├── ③ 10-Band Parametric EQ (32Hz to 16kHz Peaking Biquads) │   │
│   │    ├── ④ Harmonic Bass Exciter (2nd/3rd Harmonics + DC Blocker)│   │
│   │    ├── ⑤ Vocal Clarity Network (2.9kHz Formant + De-Esser)     │   │
│   │    ├── ⑥ Center-Preserving M/S Widener / HRTF Binaural Sound   │   │
│   │    ├── ⑦ Master Gain Output Trim Multiplier                    │   │
│   │    └── ⑧ True Lookahead Peak Limiter (4ms Buffer, -0.2 dBFS)   │   │
│   └───────────────────────────────┬────────────────────────────────┘   │
└───────────────────────────────────┼────────────────────────────────────┘
                                    │
          ┌─────────────────────────┴─────────────────────────┐
          ▼                                                   ▼
┌───────────────────────────────────┐               ┌───────────────────────────────────┐
│     Laptop / Internal Speakers    │               │       Headphones / External DAC   │
│    (65Hz Subsonic HPF Protected)  │               │      (Full 20Hz Sub-Bass + 3D)    │
└───────────────────────────────────┘               └───────────────────────────────────┘
```

---

## 📊 Empirical Benchmarks & Performance Verification

Measured on Windows 11 (64-bit) under real-time audio conditions across processing block sizes:

| Processing Block Size | Measured Latency per Block | Real-time Processing Deadline | Real-Time Headroom | Estimated CPU Load |
| :--- | :--- | :--- | :--- | :--- |
| **64 samples** | **$12.65\text{ }\mu\text{s}$** | $1333.3\text{ }\mu\text{s}$ | **$105.4\times$ faster than real-time** | **$0.95\%$** |
| **128 samples** | **$23.63\text{ }\mu\text{s}$** | $2666.7\text{ }\mu\text{s}$ | **$112.8\times$ faster than real-time** | **$0.89\%$** |
| **256 samples** | **$44.52\text{ }\mu\text{s}$** | $5333.3\text{ }\mu\text{s}$ | **$119.8\times$ faster than real-time** | **$0.83\%$** |
| **512 samples** | **$90.77\text{ }\mu\text{s}$** | $10666.7\text{ }\mu\text{s}$ | **$117.6\times$ faster than real-time** | **$0.85\%$** |
| **1024 samples** | **$181.36\text{ }\mu\text{s}$** | $21333.3\text{ }\mu\text{s}$ | **$117.8\times$ faster than real-time** | **$0.85\%$** |

* **Real-Time Memory Delta:** **`+0.00 MB`** (Strict zero-allocation real-time safety over 100,000+ blocks).
* **APO Config Cache Speed:** **$1.8\text{ ms}$** (unnecessary disk writes skipped when settings are unchanged).

---

## 🚀 Quickstart

### Option 1: Windows Installer (`SONIQ_MAX_Setup_v2.5.0.exe`)
Download **`SONIQ_MAX_Setup_v2.5.0.exe`** from [GitHub Releases](https://github.com/Rajkumsr/Soniq-Max/releases/latest) and run the installer:
* Installs **SONIQ MAX PRO** system-wide to `C:\Program Files\SONIQ MAX PRO` with Start Menu and optional Desktop / startup shortcuts.
* Automatically deploys `SoniqVSTPlugin.dll` to `C:\Program Files\EqualizerAPO\VSTPlugins\` if Equalizer APO is installed (and also works standalone via Direct Soniq Engine).
* Stores your presets, active settings, and local config cleanly in `%LOCALAPPDATA%\SONIQ_MAX\` so non-admin updates save without UAC prompts.

> [!TIP]
> Portable `--onedir` builds (`dist\SONIQ_MAX\SONIQ_MAX.exe`) keep reading and saving configuration inside their own writable folder automatically.

### Option 2: Run from Source

#### Prerequisites
* Windows 10 or 11 (64-bit)
* Python 3.10 to 3.13
* [Equalizer APO 1.3+](https://sourceforge.net/projects/equalizerapo/) installed on the system drive.

```powershell
# 1. Clone repository
git clone https://github.com/Rajkumsr/Soniq-Max.git
cd "Soniq-Max"

# 2. Initialize virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install core dependencies
pip install -r requirements.txt

# 4. Launch Desktop Application
python app_desktop.py
```

---

## 🎛️ Equalizer APO Configuration

### Clean VST Single-Directive Integration
Equalizer APO's master config file (`C:\Program Files\EqualizerAPO\config\config.txt`) includes the managed configuration:
```text
# SONIQ MAX managed include
Include: SONIQ_MAX_Config.txt
```

When active, SONIQ MAX generates `SONIQ_MAX_Config.txt` dynamically without duplicate filters:
```text
# SONIQ MAX profile: Movie
# Output mode: Speakers
# Windows Device Default Effects: Active (65 Hz speaker protection & limiter delegated to Windows)
# OEM Effect Coexistence: Realtek OmniSound active -> Stereo Width & Dialogue Clarity yielded
# Engine mode: Equalizer APO (VST Host Only) · Native SONIQ MAX VST Engine

# Native VST Plugin Processing
VSTPlugin: Library "<path-to>\SoniqVSTPlugin.dll" Bass 0.5500 Clarity 0.9000 Spatial 0.5333 Limiter 0.0 MasterGain 1.0000 Preamp -2.2 EQEnable 1.0 BassEnable 1.0 ClarityEnable 0.0 SpatialEnable 0.0 EQ32Hz -1.0 EQ64Hz +0.5 EQ125Hz +1.0 EQ250Hz -1.0 EQ500Hz +1.0 EQ1kHz +2.5 EQ2kHz +3.5 EQ4kHz +2.5 EQ8kHz +1.5 EQ16kHz +1.0 SpeakerHPF 0.0
```

---

## 🛠️ Building the VST from Source

A precompiled 64-bit DLL is included in [`vst/bin/SoniqVSTPlugin.dll`](./vst/bin/SoniqVSTPlugin.dll). If you wish to build your own binaries:

### 1. Install a 64-bit C++ Toolchain
Install the official WinLibs MinGW-w64 toolchain via WinGet:
```powershell
winget install BrechtSanders.WinLibs.POSIX.UCRT
```
*(Or install Microsoft Visual Studio Community with "Desktop development with C++".)*

### 2. Execute Automated Build
```cmd
.\vst\build_vst.bat
```
* Compiles directly with: `g++ -O3 -shared -std=c++17 -Isrc -o bin/SoniqVSTPlugin.dll src/SoniqVSTPlugin.cpp -static -static-libgcc -static-libstdc++ -Wl,--kill-at`.

---

## 🧪 Automated Testing

The codebase includes automated test suites covering both native C++ DSP and Python system integration:

### 1. Python Test Suite (59 Tests)
```powershell
pytest tests/ -v
```
* Verifies profile schema bounds, headroom calculations, APO single-directive VST generation, USB Home Theater vs. Realtek OmniSound detection & auto-yield, native 48 kHz audio feature extraction without NumPy, zero-copy `memoryview` Direct Bridge callbacks, and Soniq Sense debounce/hysteresis rules.

### 2. Native C++ DSP Verification Target (28 Tests)
```powershell
.\vst\tests\test_dsp.exe
```
* Tests digital silence, harmonic synthesis, DC blocker offset, 10-band EQ peaking accuracy, headroom preamp linearity, module bypasses, lookahead limiter under $+12\text{ dB}$ overload, mid/side mono compatibility, 4 sample rates (44.1k to 96k Hz), 6 block sizes (32 to 1024), NaN/Inf sanitization, Windows Device Effects limiter auto-fallback, and zero-allocation chunked `processInterleaved`.

---

## 📁 Repository Structure

```text
Soniq-Max/
├── app_desktop.py            # Main GUI entry point, Win32 event loop & lifecycle
├── constants.py              # System constants, 3 core profiles, and path resolvers
├── export_system_apo.py      # Equalizer APO config generator (VST SSOT & fallback mode)
├── audio_bridge.py           # Direct VST streaming engine & zero-NumPy WASAPI bridge
├── windows_audio.py          # Core Audio WASAPI endpoints, FxProperties & OEM detection
├── audio_content.py          # Native 48 kHz DSP content classifier (array/memoryview)
├── soniq_sense_daemon.py     # Headless background profile switcher daemon
├── system_tray.py            # Windows system tray menu & notification integration
├── hotkey_manager.py         # Global Win32 keyboard hotkey listener
│
├── vst/                      # Native C++ VST 2.4 Psychoacoustic Engine
│   ├── build_vst.bat         # Automated compiler detection & build script
│   ├── src/
│   │   ├── SoniqAther.hpp    # Pure C++17 SoniqAther DSP Engine (10-Band EQ, Limiter, Harmonics)
│   │   ├── SoniqVSTPlugin.cpp # VST 2.4 Adapter & Direct C-ABI Exports
│   │   └── aeffect.h         # Standard VST 2.4 C-ABI definitions
│   ├── tests/
│   │   ├── test_dsp.cpp      # Standalone 28-assertion Native C++ test harness
│   │   └── test_dsp.exe      # Compiled verification binary
│   └── bin/
│       └── SoniqVSTPlugin.dll # Native 64-bit VST 2.4 DSP plugin (~278 KB)
│
├── ui/                       # Modular CustomTkinter Interface Components
│   ├── tab_audio.py          # Centered presets, cards, volume and night mode
│   ├── tab_equalizer.py      # 10-band interactive parametric EQ sliders
│   ├── tab_smart.py          # Soniq Sense auto-adaptation & listening presets
│   ├── tab_settings.py       # VST/Direct engine controls, OEM yield, startup, hotkeys
│   ├── dialogs.py            # Custom preset modal dialog
│   └── fluent_effects.py     # Fluent tooltips & slider feedback helpers
│
├── dist/                     # Portable Production Distribution
│   └── SONIQ_MAX/            # Complete portable onedir application folder
│       ├── SONIQ_MAX.exe     # Application launcher executable
│       └── _internal/        # Python runtime & bundled SoniqVSTPlugin.dll
│
├── installer/                # Inno Setup 6 Windows Installer
│   └── SONIQ_MAX_Setup.iss   # System-wide installer script (VST deployment & AppData config)
│
├── tests/                    # Automated pytest test suite (59 tests)
│   ├── test_audio_bridge.py
│   ├── test_audio_content.py
│   ├── test_profile_and_apo.py
│   └── test_soniq_sense_daemon.py
│
├── LICENSE                   # MIT License
├── SONIQ_MAX.spec            # PyInstaller production build specification
└── requirements.txt          # Python dependency manifest
```

---

## 🔒 Security & Privacy

* **100% Offline:** Zero telemetry, analytics, or outbound network calls.
* **Audio Privacy:** Soniq Sense inspects process metadata and local loopback buffers strictly in memory; no audio is recorded, saved to disk, or transmitted.
* **Non-Destructive:** Managed configurations are sandboxed to `SONIQ_MAX_Config.txt`, preserving existing Equalizer APO calibration curves.

---

## 👨‍💻 Developed by Rajkumar Patil

**SONIQ MAX PRO** is developed and maintained by **Rajkumar Patil**.
Contributions, feature suggestions, and bug reports are warmly welcome via [GitHub Issues](https://github.com/Rajkumsr/Soniq-Max/issues).

---

## ☕ Support Soniq Max

If this project helped you configure your audio, saved you time, or made your setup smoother, consider fueling my next coding session! 

<a href="https://buymeacoffee.com/soniqmax" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" height="41" width="174"></a>

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
All third-party audio drivers, SDKs, and libraries remain the intellectual property of their respective owners.
