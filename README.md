# BIST Analiz — Markov Zincirleri + Key Levels

BIST / VIOP için iki katmanlı analiz motoru, **TradingView WebSocket** veri kaynağıyla:

1. **Markov rejim modeli** — Bull/Bear/Sideways geçiş matrisi, durağan dağılım, n-bar ileri tahmin, walk-forward backtest
2. **Key Levels indikatörü** — Bjorgum Key Levels (Pine v5) portu: ATR tabanlı destek/direnç zonları, kırılım, false break (tuzak), zon tepkisi, TSI curl

İki sinyal birleşir → **LONG / SHORT / WAIT** kararı + giriş, stop, hedef seviyeleri.

## Veri Kaynağı

TradingView WebSocket API (kimlik doğrulama gerektirmez). Desteklenen enstrümanlar:

| Sembol     | TradingView    | Açıklama                               |
|------------|----------------|----------------------------------------|
| `BIST100`  | `BIST:XU100`   | BIST 100 Endeksi                       |
| `BIST30`   | `BIST:XU030`   | BIST 30 Endeksi                        |
| `XU030D`   | `BIST:XU030`   | BIST 30 Futures — Yakın Vade (proxy)   |
| `XU030D2`  | `BIST:XU030`   | BIST 30 Futures — Sonraki Vade (proxy) |
| `THYAO`    | `BIST:THYAO`   | Türk Hava Yolları                      |
| `GARAN`    | `BIST:GARAN`   | Garanti BBVA                           |
| `ASELS`    | `BIST:ASELS`   | Aselsan                                |
| `AKBNK`    | `BIST:AKBNK`   | Akbank                                 |
| `EREGL`    | `BIST:EREGL`   | Ereğli Demir Çelik                     |
| `TUPRS`    | `BIST:TUPRS`   | Tüpraş                                 |

> **Not:** VIOP vadeli kontratları TradingView anonim WebSocket'te kısıtlı olduğundan `XU030` dayanak endeks proxy kullanılır. Baz fark ~0–5 puan olup yön analizi için ihmal edilebilir düzeydedir.

## Kurulum

```bash
uv venv .venv --python 3.12
uv pip install -p .venv -r requirements.txt
```

**Gereksinimler (`requirements.txt`):**
```
numpy>=1.26
pandas>=2.0
websocket-client>=1.6
```

## Kullanım

### CLI

```bash
# BIST100, BIST30, VIOP yakın vade analizi
.venv/Scripts/python -m bist_markov.run --tickers BIST100 BIST30 XU030D --years 5

# Dashboard API formatı (JSON çıktı)
.venv/Scripts/python -m bist_markov.run --tickers BIST100 --json
```

### Web Dashboard (Next.js)

```bash
cd dashboard
npm install
npm run dev    # http://localhost:3010
```

Dashboard `/api/analyze?ticker=BIST100&backtest=1` üzerinden Python motorunu çağırır
(repo kökündeki `.venv` gerekli), sonuçları 5 dk önbellekler.

**Dashboard panelleri:**
- **VerdictCard** — Birleşik LONG / SHORT / WAIT + 3 sinyal göstergesi
- **PlanCard** — Giriş / stop / hedef seviyeleri + Risk/Ödül oranı
- **KeyLevelsCard** — Bjorgum olay akışı (breakout, tuzak, TSI curl…)
- **MarkovCard** — Geçiş matrisi ısı haritası + durağan dağılım + ileri tahmin
- **PriceChart** — Zon bantlı SVG fiyat grafiği

### Python API

```python
from bist_markov.run import analyze

result = analyze("BIST100", years=5)
result["plan"].verdict        # LONG / SHORT / WAIT
result["plan"].stop           # stop-loss seviyesi
result["markov"]["matrix"]    # 3×3 geçiş matrisi
result["key_levels"].zones    # güncel destek/direnç zonları
```

## Mimari

```
bist_markov/
├── tv_client.py   # TradingView WebSocket OHLCV istemcisi
├── data.py        # Sembol çözümleme + veri katmanı
├── markov.py      # Markov rejim analizi
├── key_levels.py  # Bjorgum Key Levels (Pine v5 → Python portu)
├── signals.py     # Sinyal birleştirme + işlem planı
└── run.py         # CLI + dashboard API giriş noktası

dashboard/
├── app/
│   ├── page.tsx             # Ana sayfa (BIST100/BIST30/VIOP/Hisse seçici)
│   └── api/analyze/         # Next.js API route → Python subprocess
├── components/
│   ├── VerdictCard.tsx
│   ├── PlanCard.tsx
│   ├── KeyLevelsCard.tsx
│   ├── MarkovCard.tsx
│   └── PriceChart.tsx
└── lib/types.ts
```

## Notlar

- Key Levels portu: *Bjorgum Key Levels* © Bjorgum (MPL 2.0) çekirdek mantığı
- Bu araç yatırım tavsiyesi değildir; geçmiş performans gelecek getiriyi garanti etmez
