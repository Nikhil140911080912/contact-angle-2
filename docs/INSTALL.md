# Installation (Raspberry Pi)

## Requirements

| | |
|---|---|
| Board | Raspberry Pi 3B+, 4, 5 (3B+ is the minimum we planned for; it is slow but fits) |
| OS | **Raspberry Pi OS 64-bit with desktop** (Bookworm or Bullseye). Check: `uname -m` must print `aarch64`. |
| Disk | about 1 GB free (Dart SDK ≈ 600 MB unpacked) |
| Network | needed during install only (apt, `storage.googleapis.com`, `pub.dev`) |

> **32-bit OS (`armv7l`)?** Google does not ship a Dart SDK for 32-bit ARM. Re-flash with
> Raspberry Pi Imager → *Raspberry Pi OS (64-bit)*. The 3B+ supports 64-bit.

## Automatic install

```bash
unzip contact_angle_pi.zip
cd contact_angle_pi
bash scripts/install_pi.sh
```

The script, in order: checks the CPU is 64-bit → installs `python3-tk`, `python3-pil`,
`python3-pil.imagetk`, `ffmpeg`, `fswebcam`, `rpicam-apps` → downloads the Dart SDK into
`./dart-sdk/` (unless `dart` is already installed) → `dart pub get` → compiles
`build/contact_angle` → runs the 5-image self-test → adds a desktop-menu entry.

Choose a Dart version: `DART_VERSION=3.10.0 bash scripts/install_pi.sh` (default: latest stable;
must be ≥ 3.8).

Expected end of output:

```
Self-test OK (5 images).
Installed.  Start the window with:   bash scripts/run_gui.sh
```

## Swap (Pi 3B+ / 1 GB models)

Compiling can need more than 1 GB. If the compile step prints `Killed`, add swap and re-run:

```bash
sudo dphys-swapfile swapoff
sudo sed -i 's/^CONF_SWAPSIZE=.*/CONF_SWAPSIZE=2048/' /etc/dphys-swapfile
sudo dphys-swapfile setup && sudo dphys-swapfile swapon
free -m        # Swap should now show about 2047
```

`install_pi.sh` falls back automatically to a *kernel snapshot* (`build/contact_angle.dill`)
if the native compile fails; results are identical, start-up is about a second slower.

## Manual install

```bash
sudo apt install python3 python3-tk python3-pil python3-pil.imagetk ffmpeg fswebcam rpicam-apps
# Dart SDK: https://dart.dev/get-dart  (arm64 zip) → unzip → add dart-sdk/bin to PATH
dart pub get
bash scripts/build_engine.sh
build/contact_angle selftest
python3 -m gui
```

## Camera hardware

* **Pi Camera Module (CSI):** needs `rpicam-still` (Bookworm) or `libcamera-still` (Bullseye).
  Test in a terminal: `rpicam-still -o test.jpg`.
* **USB webcam:** test with `fswebcam test.jpg`. `ls /dev/video*` should list a device.
* No camera? The window still works on image files.

## Using a pre-built engine from another machine

The engine is plain Dart, so `build/contact_angle` built *on a Pi with the same OS* can be copied to
other Pis. A binary built on a PC will not run on the Pi (different CPU).

## Update / uninstall

* Update: replace the project folder with the new zip's contents, re-run `scripts/install_pi.sh`.
* Uninstall: delete the project folder and `~/.local/share/applications/contact-angle-analyzer.desktop`.
  Session results live in `~/contact_angle_sessions/` — delete when no longer needed.
