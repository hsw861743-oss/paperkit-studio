"""Beat-synced Edge-TTS synthesis + Classical Chamber Music mixer CLI for PaperKit Studio."""
import argparse
import asyncio
import json
import os
import subprocess
import edge_tts

from common import find_ffmpeg
from classical_audio import compose_classical_mix


def probe_dur(ffprobe: str, path: str) -> float:
    return float(
        subprocess.check_output(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path]
        ).decode().strip()
    )


async def build_audio(project_dir: str, script_path: str, voice: str, rate: str, pitch: str, mood: str) -> None:
    ffmpeg, ffprobe = find_ffmpeg()
    audio_dir = os.path.join(project_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    spec = json.load(open(script_path, encoding="utf-8"))
    scenes = spec["scenes"]

    tl = {"fps": spec.get("fps", 30), "scenes": [], "captions": []}
    t = 0.40
    for idx, sc in enumerate(scenes):
        sid = sc["id"]
        title = sc.get("title", sid)
        lines = sc["beats"]
        sc_start = t - (0.40 if idx == 0 else 0.12)
        beats = []
        beat_ends = []
        for li, text in enumerate(lines):
            mp3_p = os.path.join(audio_dir, f"{sid}_{li:02d}.mp3")
            wav_p = os.path.join(audio_dir, f"{sid}_{li:02d}.wav")
            if not os.path.exists(mp3_p) or os.path.getsize(mp3_p) < 500:
                for att in range(5):
                    try:
                        await edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch).save(mp3_p)
                        break
                    except Exception as e:
                        print(f"  Retry {att+1} {sid}_{li}: {e}")
                        await asyncio.sleep(1.2 * (att + 1))
            subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error", "-i", mp3_p,
                    "-af", "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB,areverse",
                    "-ar", "44100", "-ac", "1", wav_p,
                ],
                check=True,
            )
            dur = probe_dur(ffprobe, wav_p)
            beats.append(round(t - sc_start, 3))
            beat_ends.append(round(t + dur - sc_start, 3))
            tl["captions"].append(
                {"scene": sid, "beat": li, "start": round(t, 3), "end": round(t + dur, 3), "text": text, "wav": wav_p}
            )
            t += dur + 0.14
        t += 0.28 if idx < len(scenes) - 1 else 1.25
        sc_end = t - (0.12 if idx < len(scenes) - 1 else 0.0)
        tl["scenes"].append(
            {
                "id": sid, "title": title,
                "start": round(sc_start, 3), "end": round(sc_end, 3),
                "duration": round(sc_end - sc_start, 3),
                "beats": beats, "beatEnds": beat_ends,
            }
        )

    tl["total_duration"] = round(t, 3)
    tl_p = os.path.join(audio_dir, "timeline.json")
    with open(tl_p, "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=2)
    print(f"Beat-synced VO complete: {tl['total_duration']:.2f}s across {len(scenes)} scenes ({len(tl['captions'])} beats).")
    compose_classical_mix(tl_p, os.path.join(audio_dir, "final_mix.wav"), mood=mood)


def main():
    ap = argparse.ArgumentParser(description="Build PaperKit beat-synced narration and classical chamber mix.")
    ap.add_argument("--project", required=True, help="Path to the episode project directory.")
    ap.add_argument("--script", required=True, help="Path to beat-synced script JSON file.")
    ap.add_argument("--voice", default="zh-CN-YunjianNeural", help="Edge-TTS voice name.")
    ap.add_argument("--rate", default="+16%", help="Speech rate (e.g. +16%%).")
    ap.add_argument("--pitch", default="-1Hz", help="Speech pitch adjustment.")
    ap.add_argument("--mood", default="d_minor_intrigue", choices=["d_minor_intrigue", "c_minor_salon"])
    args = ap.parse_args()
    asyncio.run(build_audio(os.path.abspath(args.project), os.path.abspath(args.script), args.voice, args.rate, args.pitch, args.mood))


if __name__ == "__main__":
    main()
