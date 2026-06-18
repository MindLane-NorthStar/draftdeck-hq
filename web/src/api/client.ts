import type { PlayersResponse, Calibration, Player, Decision } from "../types";

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} -> ${r.status} ${r.statusText}`);
  return (await r.json()) as T;
}

export const api = {
  players: () => getJSON<PlayersResponse>("/v2/players"),
  player: (id: number) => getJSON<Player>(`/v2/players/${id}`),
  calibration: () => getJSON<Calibration>("/v2/calibration"),
  decision: () => getJSON<Decision>("/v2/decision"),
};
