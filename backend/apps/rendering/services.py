import array
import os
import tempfile
import wave

from django.core.files import File

from apps.dubbing.models import DubbedSegment
from apps.dubbing.services import DUB_SAMPLE_RATE
from apps.media.ffmpeg import probe, run_ffmpeg
from apps.media.models import MediaAsset
from apps.subtitles.models import SubtitleTrack
from core.exceptions import PermanentError
from core.storage import local_path

from .models import RenderOutput

COPYABLE_VIDEO = {"h264", "hevc"}


def mix_timeline(clips, total_ms, sample_rate=DUB_SAMPLE_RATE) -> array.array:
    """Place mono 16-bit clips [(start_ms, wav_path)] on a silent timeline (saturating add)."""
    import numpy as np

    timeline = np.zeros(int(total_ms * sample_rate / 1000) + sample_rate, dtype=np.int32)
    for start_ms, path in clips:
        with wave.open(path, "rb") as w:
            if w.getframerate() != sample_rate or w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise PermanentError("Synchronized clip has an unexpected audio format")
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.int32)
        offset = int(start_ms * sample_rate / 1000)
        end = min(offset + len(pcm), len(timeline))
        timeline[offset:end] += pcm[: end - offset]
    return np.clip(timeline, -32768, 32767).astype(np.int16)


def write_wav(samples, path, sample_rate=DUB_SAMPLE_RATE):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(samples.tobytes())


def run_rendering(ctx):
    run, project = ctx.run, ctx.project
    opts = {"keep_original_audio": True, "burn_subtitles": False, **run.config.get("render", {})}
    source = project.assets.filter(kind=MediaAsset.Kind.SOURCE_VIDEO).first()
    dubs = list(DubbedSegment.objects.filter(translated__segment__project=project)
                .exclude(synced_audio="").order_by("start_ms"))
    if not source or not dubs:
        raise PermanentError("Missing source video or synchronized dubbing")
    srt = SubtitleTrack.objects.filter(run=run, format="srt").first()

    with tempfile.TemporaryDirectory() as tmp:
        from contextlib import ExitStack

        with ExitStack() as stack:
            clip_paths = [(d.start_ms, stack.enter_context(local_path(d.synced_audio))) for d in dubs]
            video = stack.enter_context(local_path(source.file))
            srt_path = stack.enter_context(local_path(srt.file)) if srt else None
            info = probe(video)
            total = max(info.duration_ms, max(d.start_ms + d.final_duration_ms for d in dubs))
            dub_wav = os.path.join(tmp, "dub.wav")
            write_wav(mix_timeline(clip_paths, total), dub_wav)
            ctx.progress(40)

            out = os.path.join(tmp, "output.mp4")
            args = ["-i", video, "-i", dub_wav]
            if srt_path and not opts["burn_subtitles"]:
                args += ["-i", srt_path]
            if opts["keep_original_audio"]:
                # Duck the original under the dub: the dub is the sidechain of a compressor.
                fc = ("[1:a]asplit=2[sc][fg];[0:a][sc]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=400[bg];"
                      "[bg][fg]amix=inputs=2:duration=first:normalize=0[aout]")
            else:
                fc = "[1:a]anull[aout]"
            vf = None
            if opts["burn_subtitles"] and srt_path:
                escaped = srt_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
                vf = f"subtitles='{escaped}'"
            copy_video = info.video_codec in COPYABLE_VIDEO and vf is None
            args += ["-filter_complex", fc, "-map", "0:v:0", "-map", "[aout]"]
            if srt_path and not opts["burn_subtitles"]:
                args += ["-map", "2:0", "-c:s", "mov_text", f"-metadata:s:s:0", f"language={project.target_lang}"]
            if vf:
                args += ["-vf", vf]
            args += (["-c:v", "copy"] if copy_video else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"])
            args += ["-c:a", "aac", "-b:a", "192k", "-t", f"{total / 1000:.3f}", "-movflags", "+faststart", out]
            run_ffmpeg(args)
            ctx.progress(90)

            result = probe(out)
            if not result.has_video or not result.has_audio:
                raise PermanentError("Rendered file is missing a video or audio stream")
            RenderOutput.objects.filter(run=run).delete()
            output = RenderOutput(project=project, run=run, size_bytes=os.path.getsize(out),
                                  duration_ms=result.duration_ms, options=opts)
            safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in project.title)[:60] or "video"
            with open(out, "rb") as fh:
                output.file.save(f"{safe}_{project.target_lang}.mp4", File(fh), save=False)
            output.save()
    ctx.progress(100)
