# MutationGate — Final Demo Recording Report

**Date:** December 5, 2026  
**Output Video:** [MutationGate_Full_Demo.mp4](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/demo/MutationGate_Full_Demo.mp4)

---

## 1. Recording Environment & Tools Reused
- **Python & Browser:** `.venv` (`Python 3.12.10`, `websockets`, `Pillow`) + Microsoft Edge headless CDP (`--window-size=1920,1080`) driving live `uvicorn mutationgate.api:app` on `http://127.0.0.1:3058/` with an isolated clean SQLite DB (`MUTATIONGATE_DB_PATH=demo/tmp_build/demo_clean.db`) so no leftover test rows appear.
- **Audio Narration:** Offline Windows `System.Speech.Synthesis.SpeechSynthesizer` (`Microsoft David Desktop`, `Rate = -1`), generating per-scene 16-bit PCM WAV files (`scene_1`–`scene_9`).
- **Video Editing, Captions & Mixing:** Bundled FFmpeg `9.0.2` (`ffmpeg-win-x86_64-v9.0.2.exe` from existing `emergency-response-system\my\Lib\site-packages\imageio_ffmpeg\binaries\`) with `subtitles` (`libass`) burned-in captions from [MutationGate_Captions.srt](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/demo/MutationGate_Captions.srt).
- **Script:** [record_demo.py](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/scripts/record_demo.py)

---

## 2. Final Video & Audio Verification

| Metric | Verified Result | Source |
| :--- | :--- | :--- |
| **File Size** | `13,591,613` bytes (`~13.0 MB`) | Filesystem & script output |
| **Duration** | `00:04:12.13` (`7,564` frames) | `ffmpeg -i` |
| **Resolution & FPS** | `1920x1080` (`16:9`), `30 fps`, `yuv420p` | `ffmpeg -i` |
| **Video Stream** | `h264 (High)` (`avc1`), `267 kb/s` | `ffmpeg -i` |
| **Audio Stream** | `aac (LC)` (`mp4a`), `44100 Hz`, `stereo`, `155 kb/s` | `ffmpeg -i` |
| **Audio Volume** | `mean_volume: -23.3 dB`, `max_volume: -3.2 dB` (non-silent, no clipping) | `ffmpeg -af volumedetect` |
| **Frame Inspection** | Verified `begin.png` (`12s`), `middle.png` (`126s`), `end.png` (`240s`): `Backend: Online`, clean `Live Session Repositories`, burned-in captions | Visual inspection |

---

## 3. Deliverables
1. [MutationGate_Full_Demo.mp4](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/demo/MutationGate_Full_Demo.mp4)
2. [MutationGate_Captions.srt](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/demo/MutationGate_Captions.srt)
3. [MutationGate_Narration_Script.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/demo/MutationGate_Narration_Script.md)
4. [MutationGate_Scene_Timeline.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/demo/MutationGate_Scene_Timeline.md)
5. [DEMO_RECORDING_ENVIRONMENT_AUDIT.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/engineering/DEMO_RECORDING_ENVIRONMENT_AUDIT.md)
6. [FINAL_DEMO_RECORDING_REPORT.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/engineering/FINAL_DEMO_RECORDING_REPORT.md)
