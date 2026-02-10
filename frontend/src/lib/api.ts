import type {
  SearchResponse,
  WordFamilyCard,
  WordStatusOut,
  UserStatsResponse,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

async function fetchJSON<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export async function search(q: string, limit = 10): Promise<SearchResponse> {
  const params = new URLSearchParams({ q, limit: String(limit) });
  return fetchJSON<SearchResponse>(`${API_BASE}/search?${params}`);
}

export async function getWordFamily(
  wordFamilyId: number,
  userId?: number,
): Promise<WordFamilyCard> {
  const params = new URLSearchParams();
  if (userId) params.set("user_id", String(userId));
  const qs = params.toString();
  return fetchJSON<WordFamilyCard>(
    `${API_BASE}/word/${wordFamilyId}${qs ? `?${qs}` : ""}`,
  );
}

export async function setWordStatus(
  wordFamilyId: number,
  status: string,
  userExternalId = "anonymous",
): Promise<void> {
  const params = new URLSearchParams({ user_external_id: userExternalId });
  await fetchJSON(`${API_BASE}/user/status?${params}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ word_family_id: wordFamilyId, status }),
  });
}

export async function getUserWords(
  opts: {
    status?: string;
    sort?: string;
    limit?: number;
    offset?: number;
    userExternalId?: string;
  } = {},
): Promise<WordStatusOut[]> {
  const params = new URLSearchParams();
  params.set("user_external_id", opts.userExternalId || "anonymous");
  if (opts.status) params.set("status", opts.status);
  if (opts.sort) params.set("sort", opts.sort);
  if (opts.limit) params.set("limit", String(opts.limit));
  if (opts.offset) params.set("offset", String(opts.offset));
  return fetchJSON<WordStatusOut[]>(`${API_BASE}/user/words?${params}`);
}

export async function getUserStats(
  userExternalId = "anonymous",
): Promise<UserStatsResponse> {
  const params = new URLSearchParams({ user_external_id: userExternalId });
  return fetchJSON<UserStatsResponse>(`${API_BASE}/user/stats?${params}`);
}
