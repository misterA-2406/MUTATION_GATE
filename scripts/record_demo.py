"""Automated 1920x1080 30 FPS H.264/AAC demo recorder with burned-in captions for MutationGate.

Uses existing environment tools only:
- Windows System.Speech (Microsoft David Desktop) for offline WAV narration
- Microsoft Edge headless + CDP (websockets) for real 1920x1080 UI capture
- Pillow for 1920x1080 opening/closing title cards
- Bundled FFmpeg 9.0.2 (imageio_ffmpeg) for encoding, SRT subtitle burn-in & muxing
"""

from __future__ import annotations

import asyncio
import base64
import json
import re
import subprocess
import urllib.request
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont
import websockets


FFMPEG_EXE = Path(
    r"C:\Users\Alence\OneDrive\Desktop\tracks1\emergency-response-system\my\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
)
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
SERVER_URL = "http://127.0.0.1:3058"
CDP_PORT = 9238

OUT_DIR = Path("demo")
TMP_DIR = OUT_DIR / "tmp_build"
FINAL_MP4 = OUT_DIR / "MutationGate_Full_Demo.mp4"
SRT_FILE = OUT_DIR / "MutationGate_Captions.srt"


SCENES: List[Dict[str, Any]] = [
    {
        "id": "scene_1",
        "title": "01 Command Centre",
        "narration": (
            "Generating coding tasks is easy. Knowing whether they're any good is the hard part. "
            "A task with weak tests can pass broken code, or fail a correct fix, and nobody notices. "
            "This is MutationGate, built by team ProofForge. Our idea: don't just generate coding tasks. "
            "Prove they're worth solving. You're looking at the command centre in archived evidence mode, "
            "so everything you'll see is recorded evidence from validated runs."
        ),
        "steps": [
            ("await MG.actions.loadTrack1Overview(); MG.mode.set('evidence'); MG.views.switchTo('overview'); MG.graph.inspect(0); window.scrollTo(0, 0);", 0.8),
            ("MG.graph.inspect(2); window.scrollTo(0, 80);", 0.6),
            ("MG.graph.inspect(5); window.scrollTo(0, 180);", 0.6),
            ("MG.graph.inspect(7); window.scrollTo(0, 320);", 0.6),
            ("window.scrollTo(0, 480);", 0.6),
        ],
    },
    {
        "id": "scene_2",
        "title": "02 Repo Intelligence",
        "narration": (
            "Everything starts from a real repository. We pin Click, version 8.5.1, to one exact commit, "
            "so every task is grounded in code anyone can reproduce. Repository intelligence parses the Python source "
            "into syntax trees and maps what actually exists: modules, functions and classes. "
            "To be clear, the five tasks in this demo are curated feature blueprints for Click. "
            "We're not claiming it works on any repository."
        ),
        "steps": [
            ("MG.views.switchTo('repositories'); window.scrollTo(0, 0);", 0.8),
            ("window.scrollTo(0, 180);", 0.6),
            ("window.scrollTo(0, 360);", 0.6),
            ("window.scrollTo(0, 520);", 0.6),
            ("window.scrollTo(0, 120);", 0.6),
        ],
    },
    {
        "id": "scene_3",
        "title": "03 Task Studio",
        "narration": (
            "Task Studio holds the five generated tasks. Each is a real feature request for Click, "
            "such as a human-readable byte-size parameter type, mutually exclusive options, and a pre-invoke hook on command groups. "
            "Open one, and you get the task description, a reference solution, and regression tests. "
            "The reference solution proves the task can be solved. The tests define what solved means."
        ),
        "steps": [
            ("MG.views.switchTo('factory'); await MG.studio.selectTask('track1_types_new_param_type_42'); window.scrollTo(0, 0);", 0.9),
            ("await MG.studio.selectTask('track1_core_cli_option_rule_143'); window.scrollTo(0, 140);", 0.8),
            ("window.scrollTo(0, 320);", 0.6),
            ("await MG.studio.selectTask('track1_core_group_hook_244'); window.scrollTo(0, 180);", 0.8),
            ("window.scrollTo(0, 40);", 0.6),
        ],
    },
    {
        "id": "scene_4",
        "title": "04 Adaptive Triad",
        "narration": (
            "Now the core: the Adaptive Triad, three independent checks. MutationRunner injects small faults "
            "and asks whether the tests notice. OracleShield inspects the solution's code structure. "
            "AgentProbe runs baseline solvers to see whether the task separates good attempts from bad. "
            "In this recording AgentProbe used baseline mode. Live language-model evaluation needs an API key, and we did not run it."
        ),
        "steps": [
            ("MG.views.switchTo('gate'); await MG.triad.selectTask('track1_core_cli_option_rule_143'); window.scrollTo(0, 0);", 0.9),
            ("window.scrollTo(0, 180);", 0.6),
            ("await MG.triad.selectTask('track1_core_group_hook_244'); window.scrollTo(0, 100);", 0.8),
            ("await MG.triad.selectTask('track1_types_new_param_type_42'); window.scrollTo(0, 220);", 0.8),
        ],
    },
    {
        "id": "scene_5",
        "title": "05 Mutation Explorer",
        "narration": (
            "Here are the mutation diagnostics for the byte-size task. Twelve mutants were generated and executed. "
            "Five were killed and seven survived, a mutation score of zero point four one seven. "
            "Survivors show assertions that missed an injected fault. We show that openly, "
            "next to the triad's decision, so you can judge the evidence yourself."
        ),
        "steps": [
            ("MG.views.switchTo('mutations'); await MG.mutations.selectTask('track1_types_new_param_type_42'); window.scrollTo(0, 0);", 0.9),
            ("window.scrollTo(0, 160);", 0.6),
            ("window.scrollTo(0, 340);", 0.6),
            ("window.scrollTo(0, 80);", 0.6),
        ],
    },
    {
        "id": "scene_6",
        "title": "06 Harbor Centre",
        "narration": (
            "Accepted tasks are exported in Harbor format, version zero point two five. Harbor Centre lists all five packages. "
            "In the recorded validation, the no-op solution scores zero and the reference oracle scores one on every task. "
            "Doing nothing fails, and the correct solution passes. These results come from archived validated runs "
            "in the manifest, not from a fresh Docker run in this video."
        ),
        "steps": [
            ("MG.views.switchTo('harbor'); await MG.harbor.loadOverview(); window.scrollTo(0, 0);", 0.9),
            ("await MG.harbor.inspect('track1_core_cli_option_rule_143'); window.scrollTo(0, 220);", 0.9),
            ("MG.harbor.openFile('environment/Dockerfile');", 0.6),
            ("MG.harbor.openFile('logs/nop (nop_cli.log)');", 0.6),
            ("MG.harbor.openFile('logs/oracle (oracle_cli.log)');", 0.6),
        ],
    },
    {
        "id": "scene_7",
        "title": "07 Evidence Vault",
        "narration": (
            "The Evidence Vault is the audit trail. For each task it records provenance, patch hashes, "
            "and verification records, so every claim in this demo traces back to a stored artifact."
        ),
        "steps": [
            ("MG.views.switchTo('vault'); await MG.vault.refresh(); window.scrollTo(0, 0);", 0.9),
            ("window.scrollTo(0, 180);", 0.6),
            ("window.scrollTo(0, 360);", 0.6),
        ],
    },
    {
        "id": "scene_8",
        "title": "08 Calibration Lab",
        "narration": (
            "The Calibration Lab compares mutation score with agent outcomes across forty runs. "
            "The correlation is zero, and we say so. With a sample this small, we report no relationship rather than overclaim one."
        ),
        "steps": [
            ("MG.views.switchTo('calibration'); await MG.actions.loadCalibration(); window.scrollTo(0, 0);", 0.9),
            ("window.scrollTo(0, 220);", 0.6),
            ("window.scrollTo(0, 420);", 0.6),
        ],
    },
    {
        "id": "scene_9",
        "title": "09 Close",
        "narration": (
            "A pinned repository, five curated tasks, three independent checks, Harbor packaging, and an evidence trail, "
            "with every result labeled archived or live. MutationGate doesn't just generate coding tasks. "
            "It provides evidence that they are worth solving."
        ),
        "steps": [
            ("MG.views.switchTo('overview'); MG.graph.inspect(8); window.scrollTo(0, 0);", 0.8),
            ("MG.graph.inspect(0); window.scrollTo(0, 120);", 0.6),
        ],
    },
]


def _synthesize_wav(text: str, out_wav: Path) -> float:
    """Synthesize offline 16-bit PCM WAV via Windows System.Speech and return duration in seconds."""
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.SelectVoice('Microsoft David Desktop'); "
        "$s.Rate = -1; "
        f"$s.SetOutputToWaveFile('{str(out_wav)}'); "
        f"$s.Speak(@'\n{text}\n'@); "
        "$s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
    with wave.open(str(out_wav), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _render_title_card(title: str, subtitle: str, out_png: Path) -> None:
    img = Image.new("RGB", (1920, 1080), (9, 11, 16))
    draw = ImageDraw.Draw(img)
    draw.rectangle([160, 400, 172, 660], fill=(34, 211, 238))
    try:
        font_lg = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 72)
        font_sm = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 34)
        font_mono = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 26)
    except OSError:
        font_lg = font_sm = font_mono = ImageFont.load_default()
    draw.text((220, 415), title, fill=(241, 245, 249), font=font_lg)
    draw.text((220, 520), subtitle, fill=(148, 163, 184), font=font_sm)
    draw.text((220, 605), "pallets/click 8.5.1  |  Adaptive Triad Quality Gate  |  Harbor 0.25.0", fill=(34, 211, 238), font=font_mono)
    img.save(out_png)


def _fmt_srt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms_part = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms_part:03d}"


def _write_srt(scene_timings: List[Tuple[str, float, float]], out_srt: Path) -> None:
    """Split each scene's narration into sentence-level SRT entries synchronized to scene audio."""
    entries: List[str] = []
    idx = 1
    for narration, start_s, dur_s in scene_timings:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", narration.strip()) if s.strip()]
        total_chars = max(1, sum(len(s) for s in sentences))
        cur = start_s
        for sent in sentences:
            chunk_dur = dur_s * (len(sent) / total_chars)
            end = min(start_s + dur_s, cur + chunk_dur)
            entries.append(f"{idx}\n{_fmt_srt_ts(cur)} --> {_fmt_srt_ts(end)}\n{sent}\n")
            idx += 1
            cur = end
    out_srt.write_text("\n".join(entries), encoding="utf-8")


async def _cdp_call(ws: Any, msg_id: int, method: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
    await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
    while True:
        raw = await ws.recv()
        data = json.loads(raw)
        if data.get("id") == msg_id:
            if "error" in data:
                raise RuntimeError(f"CDP error on {method}: {data['error']}")
            return data.get("result", {})


async def _capture_all_scenes(scene_meta: List[Tuple[Dict[str, Any], Path, float]]) -> None:
    user_data = (TMP_DIR / "edge_profile").resolve()
    user_data.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            str(EDGE_EXE),
            "--headless=new",
            f"--remote-debugging-port={CDP_PORT}",
            "--remote-allow-origins=*",
            "--no-first-run",
            "--window-size=1920,1080",
            "--force-device-scale-factor=1",
            "--hide-scrollbars",
            "--disable-gpu",
            f"--user-data-dir={user_data}",
            SERVER_URL,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = None
        for _ in range(30):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=2) as r:
                    tabs = json.loads(r.read().decode("utf-8"))
                page = next((t for t in tabs if t.get("type") == "page"), None)
                if page and page.get("webSocketDebuggerUrl"):
                    ws_url = page["webSocketDebuggerUrl"]
                    break
            except Exception:
                await asyncio.sleep(0.5)
        if not ws_url:
            raise RuntimeError("Failed to connect to Edge DevTools Protocol")

        async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
            mid = 1
            await _cdp_call(ws, mid, "Page.enable"); mid += 1
            await _cdp_call(ws, mid, "Runtime.enable"); mid += 1
            await _cdp_call(ws, mid, "Emulation.setDeviceMetricsOverride", {
                "width": 1920, "height": 1080, "deviceScaleFactor": 1, "mobile": False
            }); mid += 1

            # Wait for BOTH Track 1 overview AND checkHealth() ('Backend: Online')
            for _ in range(40):
                res = await _cdp_call(ws, mid, "Runtime.evaluate", {
                    "expression": (
                        "(document.querySelectorAll('#track1TaskList > div').length >= 5) && "
                        "(document.getElementById('backendStatusBadge')?.innerText || '').includes('Online')"
                    ),
                    "returnByValue": True,
                }); mid += 1
                if res.get("result", {}).get("value") is True:
                    break
                await asyncio.sleep(0.4)

            for scene, _wav, _dur in scene_meta:
                sdir = TMP_DIR / scene["id"]
                sdir.mkdir(parents=True, exist_ok=True)
                for idx, (js_expr, settle_s) in enumerate(scene["steps"]):
                    wrapped = f"(async () => {{ {js_expr} }})()"
                    await _cdp_call(ws, mid, "Runtime.evaluate", {
                        "expression": wrapped, "awaitPromise": True
                    }); mid += 1
                    await asyncio.sleep(settle_s)
                    shot = await _cdp_call(ws, mid, "Page.captureScreenshot", {"format": "png"}); mid += 1
                    (sdir / f"step_{idx:02d}.png").write_bytes(base64.b64decode(shot["data"]))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


def _build_segment_mp4(pngs: List[Path], wav_path: Path | None, total_dur: float, out_mp4: Path) -> None:
    concat_txt = out_mp4.with_suffix(".txt")
    per_frame = total_dur / len(pngs)
    lines = []
    for p in pngs:
        lines.append(f"file '{p.resolve().as_posix()}'")
        lines.append(f"duration {per_frame:.4f}")
    lines.append(f"file '{pngs[-1].resolve().as_posix()}'")
    concat_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")

    cmd = [str(FFMPEG_EXE), "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt)]
    if wav_path is not None:
        cmd.extend(["-i", str(wav_path)])
    else:
        cmd.extend(["-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={total_dur:.3f}"])

    cmd.extend([
        "-vf", "scale=1920:1080:flags=lanczos,fps=30,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        "-t", f"{total_dur:.3f}",
        str(out_mp4),
    ])
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def main() -> None:
    assert FFMPEG_EXE.exists(), f"Missing ffmpeg at {FFMPEG_EXE}"
    assert EDGE_EXE.exists(), f"Missing Edge at {EDGE_EXE}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    with urllib.request.urlopen(f"{SERVER_URL}/api/health", timeout=15) as r:
        assert r.status == 200

    scene_meta: List[Tuple[Dict[str, Any], Path, float]] = []
    for sc in SCENES:
        wav_path = TMP_DIR / f"{sc['id']}.wav"
        dur = _synthesize_wav(sc["narration"], wav_path)
        print(f"Audio {sc['id']}: {dur:.2f}s")
        scene_meta.append((sc, wav_path, dur))

    intro_png = TMP_DIR / "intro.png"
    outro_png = TMP_DIR / "outro.png"
    _render_title_card("MutationGate", "Don't just generate coding tasks. Prove they're worth solving.", intro_png)
    _render_title_card("MutationGate — Team ProofForge", "Pinned Repository  |  Adaptive Triad  |  Harbor 0.25.0  |  Evidence Vault", outro_png)

    asyncio.run(_capture_all_scenes(scene_meta))

    segments: List[Path] = []
    intro_dur = 2.5
    intro_mp4 = TMP_DIR / "00_intro.mp4"
    _build_segment_mp4([intro_png], None, intro_dur, intro_mp4)
    segments.append(intro_mp4)

    cur_t = intro_dur
    srt_timings: List[Tuple[str, float, float]] = []
    for idx, (sc, wav_path, dur) in enumerate(scene_meta, start=1):
        pngs = sorted((TMP_DIR / sc["id"]).glob("step_*.png"))
        seg_mp4 = TMP_DIR / f"{idx:02d}_{sc['id']}.mp4"
        seg_dur = dur + 1.2
        _build_segment_mp4(pngs, wav_path, seg_dur, seg_mp4)
        segments.append(seg_mp4)
        srt_timings.append((sc["narration"], cur_t, dur))
        cur_t += seg_dur

    outro_mp4 = TMP_DIR / "99_outro.mp4"
    _build_segment_mp4([outro_png], None, 3.0, outro_mp4)
    segments.append(outro_mp4)

    _write_srt(srt_timings, SRT_FILE)

    raw_mp4 = TMP_DIR / "raw_concat.mp4"
    final_list = TMP_DIR / "all_segments.txt"
    final_list.write_text("\n".join(f"file '{s.resolve().as_posix()}'" for s in segments) + "\n", encoding="utf-8")
    subprocess.run(
        [str(FFMPEG_EXE), "-y", "-f", "concat", "-safe", "0", "-i", str(final_list), "-c", "copy", str(raw_mp4)],
        check=True, capture_output=True, text=True,
    )

    # Burn captions cleanly into final MP4
    srt_rel = SRT_FILE.as_posix()
    style = "FontName=Segoe UI,FontSize=20,PrimaryColour=&H00F1F5F9,BackColour=&HAA090B10,BorderStyle=4,Outline=0,Shadow=0,MarginV=24"
    subprocess.run(
        [
            str(FFMPEG_EXE), "-y",
            "-i", str(raw_mp4),
            "-vf", f"subtitles={srt_rel}:force_style='{style}'",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart",
            str(FINAL_MP4),
        ],
        check=True, capture_output=True, text=True,
    )
    print(f"Exported {FINAL_MP4} ({FINAL_MP4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
