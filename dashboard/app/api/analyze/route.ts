import { NextRequest, NextResponse } from "next/server";
import { execFile } from "node:child_process";
import path from "node:path";
import fs from "node:fs";

export const dynamic = "force-dynamic";
export const maxDuration = 300;

const ROOT = path.resolve(process.cwd(), "..");
const PYTHON =
  process.platform === "win32"
    ? path.join(ROOT, ".venv", "Scripts", "python.exe")
    : path.join(ROOT, ".venv", "bin", "python");

const CACHE_TTL_MS = 5 * 60 * 1000;
const cache = new Map<string, { ts: number; payload: unknown }>();

function runEngine(args: string[]): Promise<string> {
  return new Promise((resolve, reject) => {
    execFile(
      PYTHON,
      ["-m", "bist_markov.run", ...args],
      {
        cwd: ROOT,
        env: { ...process.env, PYTHONPATH: ROOT, PYTHONIOENCODING: "utf-8" },
        timeout: 240_000,
        maxBuffer: 16 * 1024 * 1024,
      },
      (err, stdout, stderr) => {
        if (err) reject(new Error(stderr?.slice(0, 600) || err.message));
        else resolve(stdout);
      }
    );
  });
}

export async function GET(req: NextRequest) {
  const ticker = (req.nextUrl.searchParams.get("ticker") || "XU030F").toUpperCase().trim();
  const backtest = req.nextUrl.searchParams.get("backtest") === "1";

  if (!/^[A-Z0-9.!=^-]{1,14}$/.test(ticker)) {
    return NextResponse.json({ error: "Gecersiz sembol" }, { status: 400 });
  }
  if (!fs.existsSync(PYTHON)) {
    return NextResponse.json(
      { error: `Python venv bulunamadi: ${PYTHON}. Repo kokunde 'uv venv .venv && uv pip install -p .venv -r requirements.txt' calistirin.` },
      { status: 500 }
    );
  }

  const key = `${ticker}:${backtest ? 1 : 0}`;
  const hit = cache.get(key);
  if (hit && Date.now() - hit.ts < CACHE_TTL_MS) {
    return NextResponse.json({ ...(hit.payload as object), cached: true });
  }

  try {
    const args = ["--tickers", ticker, "--json"];
    if (!backtest) args.push("--no-backtest");
    const stdout = await runEngine(args);
    const parsed = JSON.parse(stdout.trim().split("\n").pop() || "{}");

    if (parsed.errors?.length && !parsed.results?.length) {
      return NextResponse.json({ error: parsed.errors[0].error }, { status: 502 });
    }
    const payload = parsed.results[0];
    cache.set(key, { ts: Date.now(), payload });
    return NextResponse.json(payload);
  } catch (e) {
    return NextResponse.json({ error: e instanceof Error ? e.message : String(e) }, { status: 500 });
  }
}
