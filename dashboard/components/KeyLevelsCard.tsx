import type { Analysis } from "@/lib/types";
import { EVENT_LABELS } from "@/lib/types";

const TONE_COLOR = { bull: "var(--green)", bear: "var(--red)", neutral: "var(--muted)" } as const;

export default function KeyLevelsCard({ data }: { data: Analysis }) {
  const kl = data.key_levels;
  const dirColor =
    kl.direction === "LONG" ? "var(--green)" : kl.direction === "SHORT" ? "var(--red)" : "var(--amber)";

  return (
    <div className="card">
      <div className="card-title">Key Levels İndikatörü (Bjorgum)</div>

      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
        <span
          style={{
            fontSize: 14,
            fontWeight: 600,
            color: dirColor,
            background: "var(--surface-2)",
            border: `1px solid ${dirColor}`,
            borderRadius: 8,
            padding: "4px 14px",
          }}
        >
          {kl.direction === "NEUTRAL" ? "NÖTR" : kl.direction}
        </span>
        <span className="mono" style={{ fontSize: 13, color: "var(--muted)" }}>
          skor {kl.score >= 0 ? "+" : ""}{kl.score.toFixed(2)}
        </span>
      </div>

      <div style={{ display: "flex", gap: 16, marginBottom: 14 }}>
        <Stat label="ATR(30)" value={kl.atr?.toFixed(2) ?? "—"} />
        <Stat
          label="TSI / Sinyal"
          value={kl.tsi != null && kl.tsi_signal != null ? `${kl.tsi.toFixed(1)} / ${kl.tsi_signal.toFixed(1)}` : "—"}
          color={kl.tsi != null && kl.tsi_signal != null ? (kl.tsi > kl.tsi_signal ? "var(--green)" : "var(--red)") : undefined}
        />
      </div>

      <div style={{ fontSize: 11, color: "var(--muted)", marginBottom: 8 }}>Son olaylar (15 bar)</div>
      <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 220, overflowY: "auto" }}>
        {kl.events.length === 0 && (
          <div style={{ fontSize: 12, color: "var(--muted)" }}>Olay tespit edilmedi.</div>
        )}
        {[...kl.events].reverse().map((e, i) => {
          const meta = EVENT_LABELS[e.event] ?? { label: e.event, tone: "neutral" as const };
          return (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12 }}>
              <span style={{ width: 7, height: 7, borderRadius: "50%", background: TONE_COLOR[meta.tone], flexShrink: 0 }} />
              <span className="mono" style={{ color: "var(--muted)", fontSize: 11, flexShrink: 0 }}>{e.date}</span>
              <span style={{ color: "var(--ink)" }}>{meta.label}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Stat({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div>
      <div style={{ fontSize: 10, color: "var(--muted)" }}>{label}</div>
      <div className="mono" style={{ fontSize: 13, color: color || "var(--ink)" }}>{value}</div>
    </div>
  );
}
