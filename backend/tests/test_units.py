import wave

import numpy as np

from apps.dubbing.services import MAX_TEMPO, MIN_TEMPO, plan_sync
from apps.rendering.services import mix_timeline, write_wav
from apps.speakers.services import assign_speakers
from apps.subtitles.services import build_cues, to_srt, to_vtt
from apps.transcription.segmentation import Seg, regroup, split_long
from providers.base import SpeakerTurn


def test_regroup_merges_short_same_speaker_and_keeps_different_speakers():
    segs = [Seg(0, 800, "Hello", 1), Seg(900, 2500, "world.", 1), Seg(2600, 5000, "Other speaker.", 2)]
    out = regroup(segs)
    assert [s.text for s in out] == ["Hello world.", "Other speaker."]
    assert out[0].start_ms == 0 and out[0].end_ms == 2500


def test_regroup_never_exceeds_max_and_splits_long_segments():
    text = " ".join(f"Sentence number {i}." for i in range(12))
    out = regroup([Seg(0, 30000, text, 1)])
    assert len(out) >= 3
    assert all(s.duration <= 12000 for s in out)
    assert out[0].start_ms == 0 and out[-1].end_ms == 30000


def test_split_long_without_punctuation_is_untouched():
    assert len(split_long(Seg(0, 30000, "no punctuation here", 1), 12000)) == 1


def test_plan_sync_bounds():
    assert plan_sync(4000, 4000, 4000).tempo == 1.0
    p = plan_sync(10000, 4000, 4500)
    assert p.tempo == MAX_TEMPO and p.overflow and p.final_ms == 8000
    assert plan_sync(1000, 4000, 4000).tempo == MIN_TEMPO
    assert not plan_sync(5000, 4000, 4000).overflow  # 5000/1.25 = 4000 fits


def test_assign_speakers_by_overlap_and_nearest():
    class S:
        def __init__(self, id, a, b): self.id, self.start_ms, self.end_ms = id, a, b
    turns = [SpeakerTurn("A", 0, 1000), SpeakerTurn("B", 1000, 3000)]
    res = assign_speakers([S(1, 100, 900), S(2, 1200, 2900), S(3, 5000, 6000)], turns)
    assert res == {1: "A", 2: "B", 3: "B"}


def test_subtitles_format_and_wrapping():
    cues = build_cues([(0, 4000, "A fairly long sentence that definitely needs wrapping across two lines for readability on screen.")])
    for _, _, lines in cues:
        assert len(lines) <= 2 and all(len(l) <= 42 for l in lines)
    srt = to_srt(cues)
    assert srt.startswith("1\n00:00:00,000 --> ")
    assert to_vtt(cues).startswith("WEBVTT\n\n00:00:00.000 --> ")
    assert cues[-1][1] == 4000


def test_subtitle_min_duration():
    cues = build_cues([(0, 200, "Hi"), (5000, 6000, "Later")])
    assert cues[0][1] - cues[0][0] >= 1000


def test_mix_timeline_places_clips(tmp_path):
    clip = tmp_path / "c.wav"
    write_wav(np.full(2400, 1000, dtype=np.int16), str(clip))
    tl = mix_timeline([(500, str(clip)), (500, str(clip))], 2000)
    assert tl[12000 + 10] == 2000  # overlapping clips add
    assert tl[0] == 0
