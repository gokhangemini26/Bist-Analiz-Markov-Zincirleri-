import type { Analysis } from "@/lib/types";

export default function PlanCard({ data }: { data: Analysis }) {
  const p = data.plan;

  if (p.verdict === "WAIT") {
    return (
      <div className="card">
        <div className="card-title">İşlem Planı</div>
        <div style={{ fontSize: 13, color: "var(--amber)", lineHeight: 1.6 }}>
          Sinyaller yeterince güçlü/uyumlu değil — pozisyon önerilmiyor.
        </div>
        <Levels data={data} />
      </div>
    );
  }

  const isLong = p.verdict === "LONG";
  const rows: { label: string; value: number | null; color: string }[] = isLong
    ? [
        { label: "Hedef 2", value: p.target2, color: "var(--green)" },
        { label: "Hedef 1", value: p.target1, color: "var(--green)" },
        { label: "Giriş (piyasa)", value: p.entry_market, color: "var(--blue)" },
        { label: "Giriş (geri çekilme)", value: p.entry_pullback, color: "var(--blue)" },
        { label: "Stop-Loss", value: p.stop, color: "var(--red)" },
      ]
    : [
        { label: "Stop-Loss", value: p.stop, color: "var(--red)" },
        { label: "Giriş (tepki)", value: p.entry_pullback, color: "var(--blue)" },
        { label: "Giriş (piyasa)", value: p.entry_market, color: "var(--blue)" },
        { label: "Hedef 1", value: p.target1, color: "var(--green)" },
        { label: "Hedef 2", value: p.target2, color: "var(--green)" },
      ];

  return (
    <div className="card">
      <div className="card-title">İşlem Planı — {isLong ? "LONG" : "SHORT"}</div>
      <div style={{ display: "flex", flexDirection: "column", gap: 2, marginBottom: 12 }}>
        {rows.filter((r) => r.value != null).map((r, i) => (
          <div
            key={i}
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              padding: "8px 12px",
              borderLeft: `3px solid ${r.color}`,
              background: "var(--surface-2)",
              borderRadius: 6,
            }}
          >
            <span style={{ fontSize: 12, color: "var(--muted)" }}>{r.label}</span>
            <span className="mono" style={{ fontSize: 14, color: r.color, fontWeight: 500 }}>
              {r.value!.toLocaleString("tr-TR")}
            </span>
          </div>
        ))}
      </div>
      {p.risk_reward != null && (
        <div style={{ fontSize: 12, color: "var(--muted)" }}>
          Risk / Ödül:{" "}
          <span className="mono" style={{ color: p.risk_reward >= 1.5 ? "var(--green)" : "var(--amber)" }}>
            {p.risk_reward.toFixed(2)}
          </span>
        </div>
      )}
      <Levels data={data} />
    </div>
  );
}

function Levels({ data }: { data: Analysis }) {
  const { supports, resistances } = data.plan;
  if (!supports.length && !resistances.length) return null;
  return (
    <div style={{ marginTop: 14, paddingTop: 12, borderTop: "1px solid var(--line)", display: "flex", flexDirection: "column", gap: 6 }}>
      {resistances.length > 0 && (
        <div style={{ fontSize: 11 }}>
          <span style={{ color: "var(--red)" }}>Dirençler: </span>
          <span className="mono" style={{ color: "var(--muted)" }}>
            {resistances.map((z) => `${z.bottom.toLocaleString("tr-TR")}–${z.top.toLocaleString("tr-TR")}`).join("  ·  ")}
          </span>
        </div>
      )}
      {supports.length > 0 && (
        <div style={{ fontSize: 11 }}>
          <span style={{ color: "var(--green)" }}>Destekler: </span>
          <span className="mono" style={{ color: "var(--muted)" }}>
            {supports.map((z) => `${z.bottom.toLocaleString("tr-TR")}–${z.top.toLocaleString("tr-TR")}`).join("  ·  ")}
          </span>
        </div>
      )}
    </div>
  );
}
