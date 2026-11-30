// Downloads real daily (6 months) and hourly (1 month) prices from Yahoo Finance
// into sim/data.json for the Rewind Trading Sim. Run: node sim/fetch-data.mjs
import { writeFileSync } from 'node:fs';
const SYMBOLS = ['AAPL','NVDA','TSLA','MSFT','AMZN','GOOGL','META','AMD','NFLX','PLTR','SPY','BTC-USD'];
const get = async (s, range, interval) => {
  const r = await fetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(s)}?range=${range}&interval=${interval}`, { headers: { 'User-Agent': 'Mozilla/5.0' } });
  if (!r.ok) throw new Error(`${s} ${interval}: HTTP ${r.status}`);
  const res = (await r.json()).chart.result[0];
  const c = res.indicators.quote[0].close;
  const t = [], p = [];
  res.timestamp.forEach((ts, i) => { if (c[i] != null) { t.push(ts); p.push(+c[i].toFixed(c[i] < 10 ? 4 : 2)); } });
  return { meta: res.meta, t, p };
};
const out = { fetchedAt: new Date().toISOString(), stocks: [] };
for (const s of SYMBOLS) {
  const d = await get(s, '6mo', '1d');
  const h = await get(s, '1mo', '1h');
  out.stocks.push({ s, n: d.meta.shortName || d.meta.longName || s, cur: d.meta.currency, tz: d.meta.exchangeTimezoneName, daily: { t: d.t, p: d.p }, hourly: { t: h.t, p: h.p } });
  console.log(s, d.p.length, 'days,', h.p.length, 'hours, last', d.p.at(-1), new Date(d.t.at(-1) * 1000).toISOString());
}
writeFileSync(new URL('./data.json', import.meta.url), JSON.stringify(out));
