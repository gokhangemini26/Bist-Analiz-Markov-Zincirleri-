import type { Analysis } from "@/lib/types";

const W = 900;
const H = 300;
const PAD = { top: 14, right: 64, bottom: 22, left: 8 };

export default function PriceChart({ data }: { data: Analysis }) {
  const closes = data.spark.map((d) => d.close);
  const zones = data.key_levels.zones;
  if (closes.length < 2) return null;

  const zoneVals = zones.flatMap((z) => [z.top, z.bottom]);
  const lo = Math.min(...closes, ...zoneVals.filter((v) => v > Math.min(...closes) * 0.85));
  const hi = Math.max(...closes, ...zoneVals.filter((v) => v < Math.max(...closes) * 1.15));
  const range = hi - lo || 1;

  const x = (i: number) => PAD.left + (i / (closes.length - 1)) * (W - PAD.left - PAD.right);
  const y = (v: number) => PAD.top + (1 - (v - lo) / range) * (H - PAD.top - PAD.bottom);

  const path = closes.map((c, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(c).toFixed(1)}`).join(" ");
  const last = closes[closes.length - 1];
  const first = data.spark[0]?.date ?? "";
  const lastDate = data.spark[data.spark.length - 1]?.date ?? "";

  return (
    <div className="card">
      <div className="card-title">
        Fiyat & Zonlar — son {closes.length} bar ({first} → {lastDate})
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", height: "auto", display: "block" }}>
        {zones.map((z, i) => {
          const top = Math.min(Math.max(z.top, lo), hi);
          const bottom = Math.min(Math.max(z.bottom, lo), hi);
          if (top === bottom) return null;
          const color = z.is_bull ? "34, 197, 94" : "239, 68, 68";
          return (
            <g key={i}>
              <rect
                x={PAD.left}
                y={y(top)}
                width={W - PAD.left - PAD.right}
                height={Math.max(1, y(bottom) - y(top))}
                fill={`rgba(${color}, 0.10)`}
                stroke={`rgba(${color}, 0.35)`}
                strokeWidth={1}
              />
              <text
                x={W - PAD.right + 6}
                y={y((top + bottom) / 2) + 3}
                fill={`rgba(${color}, 0.9)`}
                fontSize={10}
                fontFamily="var(--font-mono)"
              >
                {((z.top + z.bottom) / 2).toLocaleString("tr-TR", { maximumFractionDigits: 0 })}
              </text>
            </g>
          );
        })}

        <path d={path} fill="none" stroke="var(--blue)" strokeWidth={1.8} />

        <line
          x1={PAD.left}
          x2={W - PAD.right}
          y1={y(last)}
          y2={y(last)}
          stroke="var(--ink)"
          strokeWidth={0.8}
          strokeDasharray="4 4"
          opacity={0.7}
        />
        <rect x={W - PAD.right + 2} y={y(last) - 9} width={PAD.right - 4} height={18} rx={4} fill="var(--surface-2)" stroke="var(--line)" />
        <text
          x={W - PAD.right / 2}
          y={y(last) + 3.5}
          textAnchor="middle"
          fill="var(--ink)"
          fontSize={10.5}
          fontWeight={600}
          fontFamily="var(--font-mono)"
        >
          {last.toLocaleString("tr-TR", { maximumFractionDigits: 0 })}
        </text>
      </svg>
      <div style={{ display: "flex", gap: 18, marginTop: 8, fontSize: 11, color: "var(--muted)" }}>
        <span><span style={{ color: "var(--green)" }}>■</span> Destek zonu</span>
        <span><span style={{ color: "var(--red)" }}>■</span> Direnç zonu</span>
        <span><span style={{ color: "var(--blue)" }}>—</span> Kapanış</span>
      </div>
    </div>
  );
}
