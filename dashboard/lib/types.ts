export interface Zone {
  top: number;
  bottom: number;
  is_bull: boolean;
  kind: "H" | "L";
}

export interface KLEvent {
  date: string;
  event: string;
}

export interface Analysis {
  ticker: string;
  symbol: string;
  label?: string;
  asof: string;
  bars: number;
  price: number;
  change_pct: number;
  cached?: boolean;
  markov: {
    matrix: number[][];
    stationary: number[];
    forecast: number[];
    forecast_steps: number;
    regime: "Bear" | "Sideways" | "Bull";
    signal: number;
    backtest: { sharpe: number | null; max_drawdown: number | null; n_trades: number } | null;
  };
  key_levels: {
    atr: number | null;
    tsi: number | null;
    tsi_signal: number | null;
    score: number;
    signal: number;
    direction: "LONG" | "SHORT" | "NEUTRAL";
    events: KLEvent[];
    zones: Zone[];
  };
  plan: {
    verdict: "LONG" | "SHORT" | "WAIT";
    strength: string;
    combined_signal: number;
    markov_signal: number;
    kl_signal: number;
    price: number;
    entry_market: number;
    entry_pullback: number | null;
    stop: number | null;
    target1: number | null;
    target2: number | null;
    risk_reward: number | null;
    supports: { top: number; bottom: number; kind: string }[];
    resistances: { top: number; bottom: number; kind: string }[];
    notes: string[];
  };
  spark: { date: string; close: number }[];
}

export const STATES = ["Bear", "Sideways", "Bull"] as const;

export const EVENT_LABELS: Record<string, { label: string; tone: "bull" | "bear" | "neutral" }> = {
  res_break: { label: "Direnç kırıldı", tone: "bull" },
  sup_break: { label: "Destek kırıldı", tone: "bear" },
  breakout: { label: "Breakout — tüm zonların üstü", tone: "bull" },
  breakdown: { label: "Breakdown — tüm zonların altı", tone: "bear" },
  false_break_bull: { label: "Sahte kırılım (ayı tuzağı)", tone: "bull" },
  false_break_bear: { label: "Sahte kırılım (boğa tuzağı)", tone: "bear" },
  bull_check: { label: "Destekten tepki", tone: "bull" },
  bear_check: { label: "Dirençten satış", tone: "bear" },
  curl_bull: { label: "TSI curl — boğa", tone: "bull" },
  curl_bear: { label: "TSI curl — ayı", tone: "bear" },
};
