import { STAGE_LABELS } from "@/lib/format";
import type { Run } from "@/lib/types";
import Waveform from "./Waveform";

const ICON = { pending: "○", running: "◐", succeeded: "●", failed: "✕" } as const;
const COLOR = { pending: "text-ink-400", running: "text-amber-signal", succeeded: "text-ok", failed: "text-bad" } as const;

export default function RunProgress({ run }: { run: Run }) {
  return (
    <div className="space-y-5">
      <div className="flex items-end justify-between">
        <Waveform progress={run.progress} />
        <span className="font-mono text-3xl text-amber-signal">{run.progress}%</span>
      </div>
      <ol className="grid gap-2 sm:grid-cols-3">
        {run.stages.map((s) => (
          <li key={s.name} className="rounded-md border border-ink-700 px-3 py-2 text-sm">
            <span className={`mr-2 font-mono ${COLOR[s.status]}`}>{ICON[s.status]}</span>
            {STAGE_LABELS[s.name] ?? s.name}
            {s.status === "running" && <span className="ml-2 font-mono text-xs text-ink-400">{s.progress}%</span>}
            {s.attempts > 1 && <span className="ml-2 font-mono text-xs text-ink-400">essai {s.attempts}</span>}
          </li>
        ))}
      </ol>
      {run.status === "failed" && <p role="alert" className="rounded-md border border-bad/40 bg-bad/10 p-3 text-sm text-bad">{run.error}</p>}
    </div>
  );
}
