class NoDiarizationProvider:
    """Explicit opt-out: the pipeline treats the whole video as a single speaker.

    This is a documented configuration, not a simulation: no speaker separation is
    claimed. Use PyannoteDiarizationProvider for real multi-speaker handling.
    """

    name = "none"

    def diarize(self, audio_path: str) -> list:
        return []
