export function PowerMeter({ value }: { value: number }) {
  return (
    <div>
      <div className="mb-1 flex items-end justify-between">
        <span className="text-xs uppercase tracking-[0.24em] text-[#b7aa96]">Power</span>
        <span className="display text-3xl text-[#f0c14b]">{value}</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-white/10">
        <div
          className="h-full rounded-full bg-gradient-to-r from-[#e10600] to-[#f0c14b]"
          style={{ width: `${value}%` }}
        />
      </div>
    </div>
  );
}
