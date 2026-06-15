import type { Analysis } from "@/lib/types";

const COLORS = {
  LONG: "var(--green)",
  SHORT: "var(--red)",
  WAIT: "var(--amber)",
} as const;

const DIMS = {
  LONG: "var(--green-dim)",
  SHORT: "var(--red-dim)",
  WAIT: "var(--amber-dim)",
} as const;

function Gauge({ value, label, color }: { value: number; label: string; color?: string }) {
  const pct = Math.max(-1, Math.min(1, value));
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--muted)", marginBottom: 4 }}>
        <span>{label}</span>
        <span className="mono" style={{ color: color || "var(--ink)" }}>{value >= 0 ? "+" : ""}{value.toFixed(3)}</span>
      </div>
      <div style={{ position: "relative", height: 6, background: "var(--surface-2)", borderRadius: 3, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: "50%", top: 0, bottom: 0, width: 1, background: "var(--line)" }} />
        <div
          style={{
            position: "absolute",
            top: 0,
            bottom: 0,
            left: pct >= 0 ? "50%" : `${50 + pct * 50}%`,
            width: `${Math.abs(pct) * 50}%`,
            background: pct >= 0 ? "var(--green)" : "var(--red)",
            borderRadius: 3,
            transition: "all 0.4s ease",
          }}
        />
      </div>
    </div>
  );
}

export default function VerdictCard({ data }: { data: Analysis }) {
  const { plan } = data;
  const color = COLORS[plan.verdict];
  const dim = DIMS[plan.verdict];

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div className="card-title">Birleşik Karar</div>
      <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 8 }}>
        <span
          className="mono"
          style={{
            fontSize: 34,
            fontWeight: 600,
            color,
            background: dim,
            padding: "6px 18px",
            borderRadius: 10,
            letterSpacing: "0.04em",
          }}
        >
          {plan.verdict === "WAIT" ? "BEKLE" : plan.verdict}
        </span>
        {plan.verdict !== "WAIT" && (
          <span style={{ fontSize: 12, color: "var(--muted)", border: `1px solid ${color}`, borderRadius: 6, padding: "3px 10px" }}>
            {plan.strength}
          </span>
        )}
      </div>
      <Gauge value={plan.combined_signal} label="Birleşik sinyal" color={color} />
      <Gauge value={plan.markov_signal} label="Markov rejim sinyali" />
      <Gauge value={plan.kl_signal} label="Key Levels sinyali" />
      <div style={{ marginTop: 6, display: "flex", flexDirection: "column", gap: 4 }}>
        {plan.notes.map((n, i) => (
          <div key={i} style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.5 }}>· {n}</div>
        ))}
      </div>
    </div>
  );
}
