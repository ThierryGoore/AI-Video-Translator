/** Decorative waveform bars; `progress` (0-100) lights them up like a playhead sweeping a track. */
export default function Waveform({ progress = 0, bars = 48 }: { progress?: number; bars?: number }) {
  const heights = Array.from({ length: bars }, (_, i) => 18 + Math.abs(Math.sin(i * 1.7) * 38 + Math.cos(i * 0.6) * 22));
  const lit = Math.round((progress / 100) * bars);
  return (
    <div className="flex h-16 items-center gap-[3px]" aria-hidden>
      {heights.map((h, i) => (
        <span key={i} style={{ height: `${h}%` }} className={`w-[3px] rounded-full transition-colors duration-300 ${i < lit ? "bg-amber-signal" : "bg-ink-600"}`} />
      ))}
    </div>
  );
}
