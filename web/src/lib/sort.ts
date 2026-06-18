// Explicit, typed, null-aware comparator (Spec 3.2 fix). No sentinel hacks
// (no `?? -99`, no `classRank - 2`): nulls are handled as a category and always
// sort to the end regardless of direction, with a stable player_id tiebreak so
// there are never value collisions at a sentinel boundary.
import type { Player } from "../types";

export type SortDir = "asc" | "desc";

export interface SortKey {
  field: keyof Player;
  dir: SortDir;
}

function cmpValues(a: unknown, b: unknown, dir: SortDir): number {
  const aNull = a == null;
  const bNull = b == null;
  if (aNull && bNull) return 0;
  if (aNull) return 1; // nulls last, always
  if (bNull) return -1;

  let base: number;
  if (typeof a === "number" && typeof b === "number") base = a - b;
  else base = String(a).localeCompare(String(b));

  return dir === "asc" ? base : -base;
}

export function makeComparator(key: SortKey) {
  return (p: Player, q: Player): number => {
    const c = cmpValues(p[key.field], q[key.field], key.dir);
    if (c !== 0) return c;
    return p.player_id - q.player_id; // deterministic, collision-free tiebreak
  };
}
