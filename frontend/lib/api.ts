export type WatchlistItem = {
  id: number;
  ticker: string;
  company_name?: string | null;
  created_at: string;
};

export type Signal = {
  id: number;
  ticker: string;
  trading_date: string;
  close_price: number;
  previous_close: number | null;
  price_change_pct: number;
  price_move_z_score: number;
  volume: number;
  avg_volume_20d: number;
  avg_volume_30d: number;
  volume_multiple_30d: number;
  volume_spike: boolean;
  options_volume: number | null;
  options_open_interest: number | null;
  options_volume_multiple: number | null;
  options_signal: boolean;
  suspicion_score: number;
  explanation: string;
  news: Array<{ headline?: string; source?: string; published_at?: string; url?: string | null }>;
  filings: Array<{ form_type?: string; filed_at?: string; title?: string; url?: string | null }>;
  created_at: string;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    cache: "no-store",
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  getDisclaimer: () => request<{ disclaimer: string }>("/api/disclaimer"),
  getWatchlist: () => request<WatchlistItem[]>("/api/watchlist"),
  addTicker: (ticker: string) => request<WatchlistItem>("/api/watchlist", { method: "POST", body: JSON.stringify({ ticker }) }),
  removeTicker: (ticker: string) => request<void>(`/api/watchlist/${ticker}`, { method: "DELETE" }),
  getSignals: () => request<Signal[]>("/api/signals"),
  scanNow: () => request<{ scanned: string[]; signals: Signal[] }>("/api/scan", { method: "POST" }),
};
