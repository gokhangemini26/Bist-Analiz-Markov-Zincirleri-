# BIST Analiz — Markov Zincirleri + Key Levels

BIST / VIOP icin iki katmanli analiz motoru:

1. **Markov rejim modeli** — Bull/Bear/Sideways gecis matrisi, duragan dagilim, n-bar ileri tahmin, walk-forward backtest
2. **Key Levels indikatoru** — Bjorgum Key Levels (Pine v5) portu: ATR tabanli destek/direnc zonlari, kirilim, false break (tuzak), zon tepkisi, TSI curl

Iki sinyal birlesir -> **LONG / SHORT / WAIT** karari + giris, stop, hedef seviyeleri.

## Kullanim

### CLI

```bash
uv venv .venv && uv pip install -p .venv -r requirements.txt
.venv/Scripts/python -m bist_markov.run --tickers XU030F THYAO ASELS --years 5
.venv/Scripts/python -m bist_markov.run --tickers XU030F --json   # dashboard API formati
```

### Web Dashboard (Next.js)

```bash
cd dashboard
npm install
npm run dev    # http://localhost:3010
```

Dashboard `/api/analyze?ticker=XU030F&backtest=1` uzerinden Python motorunu
cagirir (repo kokundeki `.venv` gerekli), sonuclari 5 dk onbellekler.
Icerik: birlesik LONG/SHORT/WAIT karari, islem plani (giris/stop/hedefler),
Markov gecis matrisi isi haritasi, Key Levels olay akisi, zon bantli fiyat grafigi.

Dashboard entegrasyonu icin tek giris noktasi:

```python
from bist_markov.run import analyze
result = analyze("XU030F", years=5)
result["plan"].verdict        # LONG / SHORT / WAIT
result["plan"].stop           # stop-loss seviyesi
result["markov"]["matrix"]    # 3x3 gecis matrisi
result["key_levels"].zones    # guncel destek/direnc zonlari
```

## Notlar

- VIOP kontratlari Yahoo Finance'te yok; `XU030F` -> `XU030.IS` endeks proxy ile cozulur (yon analizi icin yeterli).
- BIST hisseleri otomatik `.IS` eki alir: `THYAO` -> `THYAO.IS`.
- Key Levels portu: 'Bjorgum Key Levels' © Bjorgum (MPL 2.0) cekirdek mantigi.
