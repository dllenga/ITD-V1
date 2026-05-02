"use client";

import type { CSSProperties, FormEvent } from "react";
import { useEffect, useMemo, useState } from "react";
import { Signal, WatchlistItem, api } from "../lib/api";

const defaultDisclaimer = "This tool identifies unusual market activity. It does not prove insider trading or illegal conduct.";

export default function Home() {
  const [ticker, setTicker] = useState("");
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [disclaimer, setDisclaimer] = useState(defaultDisclaimer);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const flaggedSignals = useMemo(
    () => signals.filter((signal) => signal.volume_spike || signal.options_signal || Math.abs(signal.price_move_z_score) >= 2 || signal.suspicion_score >= 50),
    [signals]
  );

  async function refresh() {
    const [disclaimerResponse, watchlistResponse, signalResponse] = await Promise.all([
      api.getDisclaimer(),
      api.getWatchlist(),
      api.getSignals(),
    ]);
    setDisclaimer(disclaimerResponse.disclaimer);
    setWatchlist(watchlistResponse);
    setSignals(signalResponse);
  }

  useEffect(() => {
    refresh().catch((err) => setError(err.message));
  }, []);

  async function handleAddTicker(event: FormEvent) {
    event.preventDefault();
    if (!ticker.trim()) return;
    setLoading(true);
    setError(null);
    try {
      await api.addTicker(ticker);
      setTicker("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add ticker");
    } finally {
      setLoading(false);
    }
  }

  async function handleRemoveTicker(symbol: string) {
    setLoading(true);
    setError(null);
    try {
      await api.removeTicker(symbol);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to remove ticker");
    } finally {
      setLoading(false);
    }
  }

  async function handleScan() {
    setLoading(true);
    setError(null);
    try {
      const response = await api.scanNow();
      setSignals(response.signals);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Scan failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="container">
      <section className="hero">
        <p className="badge">Personal-use anomaly scanner</p>
        <h1>Market Signal Scanner</h1>
        <p>
          Monitor selected tickers for unusual share volume, outsized price moves, notable options activity,
          recent SEC filings, and relevant headlines.
        </p>
        <div className="disclaimer">{disclaimer}</div>
      </section>

      <div className="grid">
        <aside className="panel">
          <h2>Watchlist</h2>
          <form className="watchlist-form" onSubmit={handleAddTicker}>
            <input value={ticker} onChange={(event) => setTicker(event.target.value.toUpperCase())} placeholder="Ticker" />
            <button className="primary" disabled={loading} type="submit">Add</button>
          </form>
          {error ? <p className="error">{error}</p> : null}
          <ul className="ticker-list">
            {watchlist.map((item) => (
              <li className="ticker-row" key={item.id}>
                <strong>{item.ticker}</strong>
                <button className="danger" disabled={loading} onClick={() => handleRemoveTicker(item.ticker)}>Remove</button>
              </li>
            ))}
          </ul>
        </aside>

        <section className="panel">
          <div className="toolbar">
            <div>
              <h2>Dashboard</h2>
              <p>{flaggedSignals.length} flagged ticker(s) from the latest scans.</p>
            </div>
            <button className="secondary" disabled={loading} onClick={handleScan}>{loading ? "Scanning..." : "Run scan now"}</button>
          </div>
          <div className="signal-grid">
            {signals.length === 0 ? <p>No scans yet. Run a scan to populate the dashboard.</p> : null}
            {signals.map((signal) => (
              <article className="signal-card" key={`${signal.ticker}-${signal.trading_date}`}>
                <div className="signal-header">
                  <div>
                    <h3>{signal.ticker}</h3>
                    <p>Scan date: {signal.trading_date}</p>
                    <span className="badge">{signal.volume_spike ? "Volume spike" : "Volume normal"}</span>
                    <span className="badge">{signal.options_signal ? "Options signal" : "Options normal"}</span>
                  </div>
                  <div className="score" style={{ "--score": `${signal.suspicion_score}%` } as CSSProperties}>
                    {signal.suspicion_score}
                  </div>
                </div>

                <div className="metrics">
                  <Metric label="Price change" value={`${signal.price_change_pct.toFixed(2)}%`} />
                  <Metric label="Volume multiple" value={`${signal.volume_multiple_30d.toFixed(2)}x`} />
                  <Metric label="Price z-score" value={signal.price_move_z_score.toFixed(2)} />
                  <Metric label="Options multiple" value={signal.options_volume_multiple ? `${signal.options_volume_multiple.toFixed(2)}x` : "N/A"} />
                </div>

                <p>{signal.explanation}</p>
                <div className="links">
                  <strong>Recent news</strong>
                  {signal.news.length ? signal.news.map((item, index) => (
                    item.url ? <a href={item.url} key={index} target="_blank" rel="noreferrer">{item.headline}</a> : <span key={index}>{item.headline}</span>
                  )) : <span>No recent headlines returned.</span>}
                  <strong>SEC filings</strong>
                  {signal.filings.length ? signal.filings.map((filing, index) => (
                    filing.url ? <a href={filing.url} key={index} target="_blank" rel="noreferrer">{filing.title ?? filing.form_type}</a> : <span key={index}>{filing.title ?? filing.form_type}</span>
                  )) : <span>No recent Form 4 or 8-K filings returned.</span>}
                </div>
              </article>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
