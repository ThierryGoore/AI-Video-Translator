from dataclasses import dataclass
from typing import Callable

from apps.jobs.models import JobStage, PipelineRun


@dataclass
class StageContext:
    run: PipelineRun
    stage: JobStage

    @property
    def project(self):
        return self.run.project

    def progress(self, pct: int):
        pct = max(0, min(100, int(pct)))
        if pct != self.stage.progress:
            self.stage.progress = pct
            self.stage.save(update_fields=["progress", "updated_at"])


StageFunc = Callable[[StageContext], None]
