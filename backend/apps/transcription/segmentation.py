"""Pure functions that regroup raw ASR segments into dubbing-sized segments (2-12 s)."""
import re
from dataclasses import dataclass, replace
from typing import Optional

_SENTENCE_END = re.compile(r"[.!?…。！？]['\")\]]*$")
_SPLIT = re.compile(r"(?<=[.!?…。！？])\s+")


@dataclass(frozen=True)
class Seg:
    start_ms: int
    end_ms: int
    text: str
    speaker_id: Optional[object] = None
    confidence: Optional[float] = None

    @property
    def duration(self):
        return self.end_ms - self.start_ms


def split_long(seg: Seg, max_ms: int) -> list:
    """Split a long segment at sentence boundaries, time proportional to text length."""
    if seg.duration <= max_ms:
        return [seg]
    sentences = [s for s in _SPLIT.split(seg.text.strip()) if s]
    if len(sentences) < 2:
        return [seg]
    total = sum(len(s) for s in sentences) or 1
    pieces, cursor = [], seg.start_ms
    for s in sentences:
        end = cursor + round(seg.duration * len(s) / total)
        pieces.append(replace(seg, start_ms=cursor, end_ms=end, text=s))
        cursor = end
    pieces[-1] = replace(pieces[-1], end_ms=seg.end_ms)
    # regroup pieces greedily up to max_ms
    out, cur = [], pieces[0]
    for p in pieces[1:]:
        if p.end_ms - cur.start_ms <= max_ms:
            cur = replace(cur, end_ms=p.end_ms, text=f"{cur.text} {p.text}")
        else:
            out.append(cur)
            cur = p
    out.append(cur)
    return out


def regroup(segments, min_ms=2000, max_ms=12000, max_gap_ms=600) -> list:
    """Merge short/unfinished segments of the same speaker, split overly long ones."""
    expanded = []
    for s in segments:
        expanded.extend(split_long(s, max_ms))
    out = []
    for s in expanded:
        if out:
            prev = out[-1]
            gap = s.start_ms - prev.end_ms
            merged = s.end_ms - prev.start_ms
            wants_merge = prev.duration < min_ms or not _SENTENCE_END.search(prev.text.strip())
            if prev.speaker_id == s.speaker_id and gap <= max_gap_ms and merged <= max_ms and wants_merge:
                out[-1] = replace(prev, end_ms=s.end_ms, text=f"{prev.text.strip()} {s.text.strip()}")
                continue
        out.append(s)
    return out
