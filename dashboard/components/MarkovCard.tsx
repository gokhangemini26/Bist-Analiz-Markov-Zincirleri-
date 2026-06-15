import type { Analysis } from "@/lib/types";
import { STATES } from "@/lib/types";

const STATE_TR: Record<string, string> = { Bear: "Ayı", Sideways: "Yatay", Bull: "Boğa" };
const STATE_COLOR: Record<string, string> = {
  Bear: "var(--red)",
  Sideways: "var(--amber)",
  Bull: "var(--green)",
};

function ProbBar({ probs, label }: { probs: number[]; label: string }) {
  return (
    <div style={{ marginBottom: 8 }}>
      <div style={{ fontSize: 11, color: "var(--muted)", marginBottom: 4 }}>{label}</div>
      <div style={{ display: "flex", height: 18, borderRadius: 5, overflow: "hidden", gap: 1 }}>
        {probs.map((p, i) => (
          <div
            key={i}
            title={`${STATE_TR[STATES[i]]}: ${(p * 100).toFixed(1)}%`}
            style={{
              width: `${p * 100}%`,
              background: STATE_COLOR[STATES[i]],
              opacity: 0.75,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              minWidth: p > 0.08 ? undefined : 0,
            }}
          >
            {p > 0.12 && (
              <span className="mono" style={{ fontSize: 9, color: "#05070c", fontWeight: 600 }}>
                {(p * 100).toFixed(0)}%
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function MarkovCard({ data }: { data: Analysis }) {
  const m = data.markov;
  const regimeColor = STATE_COLOR[m.regime];

  return (
    <div className="card">
      <div className="card-title">Markov Rejim Analizi</div>

      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
        <span
          style={{
            fontSize: 14,
            fontWeight: 600,
            color: regimeColor,
            background: "var(--surface-2)",
            border: `1px solid ${regimeColor}`,
            borderRadius: 8,
            padding: "4px 14px",
          }}
        >
          {STATE_TR[m.regime]} Rejimi
        </span>
        <span className="mono" style={{ fontSize: 13, color: m.signal >= 0 ? "var(--green)" : "var(--red)" }}>
          {m.signal >= 0 ? "+" : ""}{m.signal.toFixed(4)}
        </span>
      </div>

      <div style={{ fontSize: 11, color: "var(--muted)", marginBottom: 6 }}>
        Geçiş matrisi (satır → sütun)
      </div>
      <table style={{ width: "100%", borderCollapse: "collapse", marginBottom: 16 }}>
        <thead>
          <tr>
            <th />
            {STATES.map((s) => (
              <th key={s} style={{ fontSize: 10, color: STATE_COLOR[s], fontWeight: 500, padding: 4 }}>
                {STATE_TR[s]}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {m.matrix.map((row, i) => (
            <tr key={i}>
              <td style={{ fontSize: 10, color: STATE_COLOR[STATES[i]], padding: 4, fontWeight: 500 }}>
                {STATE_TR[STATES[i]]}
              </td>
              {row.map((v, j) => (
                <td
                  key={j}
                  className="mono"
                  style={{
                    textAlign: "center",
                    padding: "7px 4px",
                    fontSize: 12,
                    borderRadius: 6,
                    background: `rgba(59, 130, 246, ${v * 0.55})`,
                    color: v > 0.5 ? "#fff" : "var(--ink)",
                    border: i === j ? "1px solid var(--blue)" : "1px solid transparent",
                  }}
                >
                  {(v * 100).toFixed(1)}%
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>

      <ProbBar probs={m.stationary} label="Durağan dağılım (uzun vade denge)" />
      <ProbBar probs={m.forecast} label={`${m.forecast_steps} bar ileri tahmin`} />

      {m.backtest && (
        <div style={{ display: "flex", gap: 16, marginTop: 12, paddingTop: 12, borderTop: "1px solid var(--line)" }}>
          <Stat label="Sharpe (WF)" value={m.backtest.sharpe?.toFixed(3) ?? "—"} />
          <Stat label="Max DD" value={m.backtest.max_drawdown != null ? `${(m.backtest.max_drawdown * 100).toFixed(1)}%` : "—"} />
          <Stat label="İşlem" value={String(m.backtest.n_trades)} />
        </div>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div style={{ fontSize: 10, color: "var(--muted)" }}>{label}</div>
      <div className="mono" style={{ fontSize: 13 }}>{value}</div>
    </div>
  );
}
