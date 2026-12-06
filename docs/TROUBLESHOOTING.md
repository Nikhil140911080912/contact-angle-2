# Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Installer: "32-bit Raspberry Pi OS detected" | Re-flash **Raspberry Pi OS (64-bit)**. Check with `uname -m` → `aarch64`. |
| `Could not download …dartsdk…zip` | No internet/proxy, or that Dart version doesn't exist. Try `DART_VERSION=3.10.0 bash scripts/install_pi.sh` or install Dart manually and re-run. |
| `dart pub get` fails / "Failed to resolve" | `pub.dev` not reachable. Check the network or proxy (`export HTTPS_PROXY=…`). |
| Compile prints `Killed` | Out of memory — add swap ([INSTALL.md](INSTALL.md#swap-pi-3b--1-gb-models)); the script already tries the snapshot fallback. |
| Window: "Analysis engine not built" | Run `bash scripts/install_pi.sh` (or `scripts/build_engine.sh`). |
| `ModuleNotFoundError: tkinter` / `PIL.ImageTk` | `sudo apt install python3-tk python3-pil.imagetk`. |
| Live view stays empty / "camera stopped" | The status line shows the camera tool's error. Test `rpicam-vid -t 3000 -n -o /dev/null` (Pi camera) or `ffmpeg -f v4l2 -i /dev/video0 -frames:v 1 t.jpg` (USB) in a terminal. Another program may hold the camera. The preview needs `rpicam-vid`/`libcamera-vid` (part of rpicam-apps) or `ffmpeg`. |
| Live view is slow / jerky | Expected on a 3B+ (about 8 frames/s at 640 px wide). It is only for framing; the capture uses the full resolution. |
| Window is cut off / has scrollbars | It is designed for 800×480; run `bash scripts/run_gui.sh --fullscreen`. If the desktop panel overlaps, use full-screen (Esc toggles). |
| Touch does nothing / is offset | The touch panel must appear as a mouse. SPI panels (XPT2046) need the `ads7846` overlay in `/boot/firmware/config.txt` (or the vendor's driver script); calibrate with `xinput_calibrator`. Check with `xinput list`. If a long press opens a right-click menu, use shorter holds on [−]/[+]. |
| Cannot find my USB stick in the picker | Tap **USB**. The stick must be mounted (it appears under `/media/<user>/`); unplug/replug and wait for the desktop to mount it. |
| Camera box says "(no camera found)" | CSI: `rpicam-still -o t.jpg` must work in a terminal; enable the camera/check the ribbon cable; install `rpicam-apps`. USB: `ls /dev/video*`, `sudo apt install fswebcam`. |
| "Camera capture failed … device busy" | Another program (live preview, `rpicam-hello`) holds the camera. Close it. |
| Caution *baseline_suspect* or an angle far from what you expect | The surface top was not found (light or textured surface, bright reflection inside the drop). Draw a box (drag on the image) around the drop and a little of the surface top, ending just below the surface top, then ANALYSE again. |
| Capture is dark/blurry | Press **Tune** or open **Camera sliders** and set **Shutter** (e.g. 8000), light the back panel evenly, fix focus ([CAPTURE_GUIDE.md](CAPTURE_GUIDE.md)). |
| **Photo check: Surface not visible** / "No angle could be measured" | The surface line is not in the picture. Position the camera level with the surface so it appears as a band/edge beside the drop ([PARAMETERS.md](PARAMETERS.md)). |
| Result says "No angle could be measured" (other) | No clear drop silhouette: check back-light, exposure (background must not clip), that the drop and substrate edge are fully in frame. |
| Angle ≈ 90–95° on a clearly superhydrophobic drop | Wrong object/feature traced. Remove the region box and re-run; check the *Analysed* tab; improve contrast. |
| Left and right differ by > 8° | Tilted substrate or non-symmetric drop; re-level the stage; make sure the box contains only the drop. |
| Very slow | Expected on a 3B+ ([PERFORMANCE.md](PERFORMANCE.md)). Lower *Max width*, close other programs. |
| `angle_calibration_profile.json not found` | Run from the project folder, or set `CONTACT_ANGLE_CALIBRATION=/full/path/to/angle_calibration_profile.json`. |
| Window freezes during analysis | It should not (the engine runs in the background). If the Pi is swapping heavily, wait or *Cancel*. |
| Self-test FAILED | Re-run once; then run `build/contact_angle analyze data/selftest/imagej_1.jpg --verbose` and send the output to the maintainer. Do not trust measurements until it passes. |

Engine logs: add `--verbose` on the command line (the window hides them).
