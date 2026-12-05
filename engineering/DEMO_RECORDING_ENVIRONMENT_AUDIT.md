# MutationGate — Demo Recording Environment Audit (Phase 1)

**Audit Date:** December 5, 2026  
**OS:** Windows (`Python 3.12.10` in `.venv` + `C:\Users\Alence\OneDrive\Desktop\tracks1\emergency-response-system\my\Scripts\python.exe`)

---

## 1. Existing Demo Assets & Infrastructure Discovered
- `demo_output/mutationgate_demo.mp4` (`7,632,012` bytes, created `2026-12-04 13:21:09`)
- `demo_output/DEMO_WALKTHROUGH_REPORT.md` (notes earlier recording used manual capture)
- `C:\Users\Alence\OneDrive\Desktop\tracks1\emergency-response-system\my\`:
  - `imageio_ffmpeg` → bundles `ffmpeg-win-x86_64-v9.0.2.exe`
  - `cv2` (OpenCV)
  - `edge_tts` (installed, but returned `NoAudioReceived` from Microsoft endpoint on test)
- `.venv`: `websockets` (`15.0.1`), `Pillow` (`13.0.0`), `httpx` (`0.28.1`)
- System browsers: `C:\Program Files\Google\Chrome\Application\chrome.exe` and `msedge.exe`
- Windows built-in TTS: `System.Speech.Synthesis.SpeechSynthesizer` (`Microsoft David Desktop`, `Microsoft Hazel Desktop`, `Microsoft Zira Desktop`) — 100% offline, zero API quota.

---

## 2. Recommended Reuse Strategy (Zero New Installs)
1. **Audio Narration:** Generate per-scene 16-bit PCM WAV files via Windows `System.Speech` (`Microsoft David Desktop`, `Rate = -1`).
2. **Real Browser Capture (`1920x1080`):** Drive `chrome.exe --headless=new --remote-debugging-port=9233 --window-size=1920,1080` via `.venv` `websockets` (CDP `Runtime.evaluate` + `Page.captureScreenshot`) against live `uvicorn mutationgate.api:app`.
3. **Video Editing, Audio Mixing & Verification:** Assemble per-scene `1920x1080` 30 FPS H.264 + AAC segments and concatenate into `demo/MutationGate_Full_Demo.mp4` using the existing `ffmpeg-win-x86_64-v9.0.2.exe`, then verify streams + `volumedetect` + `cv2.VideoCapture`.
