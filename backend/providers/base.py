"""Ports (interfaces) implemented by every AI provider adapter.

Stages depend only on these protocols, never on a concrete vendor.
"""
from dataclasses import dataclass, field
from typing import Optional, Protocol, Sequence


@dataclass(frozen=True)
class RawSegment:
    start_ms: int
    end_ms: int
    text: str
    confidence: Optional[float] = None


@dataclass(frozen=True)
class TranscriptionResult:
    language: str
    segments: list = field(default_factory=list)  # list[RawSegment]


@dataclass(frozen=True)
class SpeakerTurn:
    speaker: str
    start_ms: int
    end_ms: int


@dataclass(frozen=True)
class Voice:
    voice_id: str
    language: str
    label: str
    gender: str = ""


class TranscriptionProvider(Protocol):
    name: str

    def transcribe(self, audio_path: str, language: Optional[str]) -> TranscriptionResult: ...


class DiarizationProvider(Protocol):
    name: str

    def diarize(self, audio_path: str) -> list:
        """Return list[SpeakerTurn]. An empty list means "no diarization"."""


class TranslationProvider(Protocol):
    name: str

    def translate(
        self,
        texts: Sequence[str],
        source_lang: str,
        target_lang: str,
        context: Sequence[str] = (),
        max_chars: Optional[Sequence[Optional[int]]] = None,
    ) -> list:
        """Return one translation per input text, in order.

        `max_chars` is a soft length target (used to keep dubbing in sync); providers
        that cannot honour it may ignore it.
        """


class TTSProvider(Protocol):
    name: str

    def list_voices(self, language: str) -> list: ...

    def synthesize(self, text: str, voice_id: str, language: str, out_path: str) -> None:
        """Write a WAV file to `out_path`."""
