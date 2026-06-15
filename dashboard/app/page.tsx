"use client";

import React from "react";
import type { Analysis } from "@/lib/types";
import VerdictCard from "@/components/VerdictCard";
import MarkovCard from "@/components/MarkovCard";
import KeyLevelsCard from "@/components/KeyLevelsCard";
import PlanCard from "@/components/PlanCard";
import PriceChart from "@/components/PriceChart";

const PRIMARY = [
  { id: "BIST100", label: "BIST 100" },
  { id: "BIST30",  label: "BIST 30" },
  { id: "XU030D",  label: "XU030 Yakın Vade" },
  { id: "XU030D2", label: "XU030 Sonraki Vade" },
];
const STOCKS = ["THYAO", "ASELS", "GARAN", "AKBNK", "EREGL", "TUPRS"];

export default function Dashboard() {
  const [ticker, setTicker] = React.useState("BIST100");
  const [input, setInput] = React.useState("BIST100");
  const [backtest, setBacktest] = React.useState(false);
  const [data, setData] = React.useState<Analysis | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState("");

  const load = React.useCallback(async (t: string, bt: boolean) => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`/api/analyze?ticker=${encodeURIComponent(t)}&backtest=${bt ? 1 : 0}`);
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
      setData(json);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    load(ticker, backtest);
  }, [ticker, backtest, load]);

  const pick = (id: string) => { setInput(id); setTicker(id); };
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const t = input.toUpperCase().trim();
    if (t) setTicker(t);
  };

  const btnStyle = (id: string) => ({
    background: ticker === id ? "var(--blue-dim)" : "var(--surface)",
    border: `1px solid ${ticker === id ? "var(--blue)" : "var(--line)"}`,
    color: ticker === id ? "var(--blue)" : "var(--muted)",
    borderRadius: 7,
    padding: "6px 14px",
    fontSize: 12,
    transition: "all 0.2s",
    cursor: "pointer",
  });

  return (
    <main style={{ maxWidth: 1280, margin: "0 auto", padding: "28px 24px 60px" }}>
      <header style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 16, marginBottom: 20 }}>
        <div>
          <h1 style={{ fontSize: 19, fontWeight: 600, letterSpacing: "0.02em" }}>
            BIST <span style={{ color: "var(--blue)" }}>MARKOV</span> DASHBOARD
          </h1>
          <p style={{ fontSize: 11, color: "var(--muted)", marginTop: 2 }}>
            Markov rejim zinciri + Bjorgum Key Levels · TradingView verisi
          </p>
        </div>

        <form onSubmit={submit} style={{ display: "flex", gap: 8, marginLeft: "auto", alignItems: "center" }}>
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11, color: "var(--muted)", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={backtest}
              onChange={(e) => setBacktest(e.target.checked)}
              style={{ accentColor: "var(--blue)" }}
            />
            Backtest
          </label>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Sembol (örn. THYAO)"
            style={{
              background: "var(--surface)",
              border: "1px solid var(--line)",
              borderRadius: 8,
              padding: "9px 14px",
              color: "var(--ink)",
              fontSize: 13,
              width: 170,
              outline: "none",
            }}
          />
          <button
            type="submit"
            disabled={loading}
            style={{
              background: "var(--blue)",
              color: "#fff",
              border: "none",
              borderRadius: 8,
              padding: "9px 18px",
              fontSize: 13,
              fontWeight: 500,
              opacity: loading ? 0.6 : 1,
              transition: "opacity 0.2s",
              cursor: "pointer",
            }}
          >
            {loading ? "Analiz..." : "Analiz Et"}
          </button>
        </form>
      </header>

      {/* Ana endeks / VIOP butonları */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
        {PRIMARY.map((p) => (
          <button key={p.id} onClick={() => pick(p.id)} style={btnStyle(p.id)}>
            {p.label}
          </button>
        ))}
      </div>

      {/* Hisse senetleri */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 24 }}>
        <span style={{ fontSize: 10, color: "var(--muted)", alignSelf: "center", marginRight: 4 }}>Hisseler:</span>
        {STOCKS.map((q) => (
          <button key={q} onClick={() => pick(q)} className="mono" style={btnStyle(q)}>
            {q}
          </button>
        ))}
      </div>

      {error && (
        <div className="card" style={{ borderColor: "var(--red)", color: "var(--red)", fontSize: 13, marginBottom: 20 }}>
          {error}
        </div>
      )}

      {loading && !data && (
        <div className="card loading-pulse" style={{ textAlign: "center", padding: 60, color: "var(--muted)", fontSize: 13 }}>
          TradingView&apos;den veri çekiliyor ve analiz ediliyor — ilk yükleme ~10-20 sn sürebilir...
        </div>
      )}

      {data && (
        <div style={{ opacity: loading ? 0.5 : 1, transition: "opacity 0.3s" }}>
          <div style={{ display: "flex", flexWrap: "wrap", alignItems: "baseline", gap: 14, marginBottom: 18 }}>
            <span className="mono" style={{ fontSize: 30, fontWeight: 600 }}>
              {data.price.toLocaleString("tr-TR")}
            </span>
            <span className="mono" style={{ fontSize: 15, color: data.change_pct >= 0 ? "var(--green)" : "var(--red)" }}>
              {data.change_pct >= 0 ? "▲" : "▼"} {Math.abs(data.change_pct).toFixed(2)}%
            </span>
            <span style={{ fontSize: 12, color: "var(--muted)" }}>
              {data.label || data.ticker} · {data.symbol} · {data.asof} · {data.bars} bar
              {data.cached ? " · önbellek" : ""}
            </span>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(330px, 1fr))", gap: 16, marginBottom: 16 }}>
            <VerdictCard data={data} />
            <PlanCard data={data} />
            <KeyLevelsCard data={data} />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "minmax(340px, 5fr) minmax(420px, 7fr)", gap: 16 }}>
            <MarkovCard data={data} />
            <PriceChart data={data} />
          </div>

          <p style={{ marginTop: 22, fontSize: 11, color: "var(--muted)", lineHeight: 1.6 }}>
            Veri kaynağı: TradingView WebSocket API. VIOP vadeli kontratlar (XU030D) TradingView anonim
            API&apos;sinde erişim kısıtlı olduğundan XU030 dayanak endeks proxy kullanılır; baz fark ~0-5 puan
            olup yon analizi için ihmal edilebilir düzeydedir. Bu araç yatırım tavsiyesi değildir.
          </p>
        </div>
      )}
    </main>
  );
}
