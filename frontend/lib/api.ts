const API_URL = (process.env.NEXT_PUBLIC_API_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message: string, public readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

function authHeaders(init?: RequestInit): Headers {
  const headers = new Headers(init?.headers);
  headers.set("Accept", "application/json");
  if (init?.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("hamnavaz_token");
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }
  return headers;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, { ...init, headers: authHeaders(init), cache: "no-store" });
  if (!res.ok) {
    let detail = "ارتباط با سرویس همنواز ناموفق بود";
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {}
    throw new ApiError(detail, res.status);
  }
  return res.json() as Promise<T>;
}

export type AuthResponse = { access_token: string; token_type: string };
export type Musician = { id: string; user_id: number; display_name: string; city_name?: string | null; city?: string | null; bio?: string | null; avatar_url?: string | null; is_verified?: boolean; is_online?: boolean; last_seen_at?: string | null };
export type MusicianSearchParams = { q?: string; page?: number; limit?: number; city_id?: number; city?: string; instrument_id?: string; instrument?: string; level?: string; skill?: string; style?: string; online?: boolean };
export type MatchResult = { user_id: number; profile_id: string; display_name: string; city?: string; match_score: number; reasons: string[] };
export type Notification = { id: number; user_id: number; title: string; text: string; is_read: boolean; created_at: string };
export type Message = { id: string; sender_profile_id: string; receiver_profile_id: string; text: string; is_read: boolean; created_at?: string };
export type CollaborationRequest = { id: string; from_profile_id: string; to_profile_id: string; message?: string | null; status: string; created_at?: string };

export async function login(email: string, password: string): Promise<AuthResponse> { return request<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }); }
export async function register(username: string, email: string, password: string) { return request<{ id: number; username: string; email: string }>("/auth/register", { method: "POST", body: JSON.stringify({ username, email, password }) }); }

export async function searchMusicians(params: MusicianSearchParams = {}) {
  const query = new URLSearchParams();
  query.set("page", String(params.page ?? 1)); query.set("limit", String(params.limit ?? 20));
  if (params.q?.trim()) query.set("q", params.q.trim()); if (params.city_id != null) query.set("city_id", String(params.city_id));
  if (params.city?.trim()) query.set("city", params.city.trim()); if (params.instrument_id) query.set("instrument_id", params.instrument_id);
  if (params.instrument?.trim()) query.set("instrument", params.instrument.trim()); if (params.level) query.set("level", params.level);
  if (params.skill?.trim()) query.set("skill", params.skill.trim()); if (params.style?.trim()) query.set("style", params.style.trim()); if (params.online) query.set("online", "true");
  return request<{ total: number; page: number; limit: number; pages: number; results: Musician[] }>(`/search/musicians?${query.toString()}`);
}

export async function getMusician(id: string) { return request<{ user?: Record<string, unknown>; profile: Musician; instruments: Array<Record<string, unknown>> }>(`/musician/${encodeURIComponent(id)}`); }
export const getMyMatches = (limit = 20, minScore = 0) => request<MatchResult[]>(`/match/me?limit=${limit}&min_score=${minScore}`);
export const sendCollaboration = (profileId: string, message?: string) => request<CollaborationRequest>(`/collaboration-request/`, { method: "POST", body: JSON.stringify({ profile_id: profileId, message }) });
export const getCollaborationInbox = () => request<CollaborationRequest[]>("/collaboration-request/inbox");
export const acceptCollaboration = (id: string) => request<{ id: string; status: string }>(`/collaboration-request/${encodeURIComponent(id)}/accept`, { method: "PUT" });
export const rejectCollaboration = (id: string) => request<{ id: string; status: string }>(`/collaboration-request/${encodeURIComponent(id)}/reject`, { method: "PUT" });
export const sendMessage = (receiverProfileId: string, text: string) => request<Message>(`/messages/`, { method: "POST", body: JSON.stringify({ receiver_profile_id: receiverProfileId, text }) });
export const getNotifications = () => request<Notification[]>("/notifications/");
export const markNotificationRead = (id: number) => request(`/notifications/${id}/read`, { method: "PUT" });
export const getMessages = () => request<Message[]>("/messages/");
export const getFavorites = () => request<unknown[]>("/favorites/");
export const deleteFavorite = (profileId: string) => request(`/favorites/${encodeURIComponent(profileId)}`, { method: "DELETE" });
export const getRatings = (profileId: string) => request<unknown[]>(`/ratings/profile/${encodeURIComponent(profileId)}`);

export type ProfileInput = { display_name: string; city: string; bio: string };
export type Instrument = { id: string; name: string; description?: string | null };
export const getMyProfile = () => request<Musician>("/musician/me");
export const getInstruments = () => request<Instrument[]>("/instrument/");
export function createProfile(data: ProfileInput) {
  const query = new URLSearchParams(data);
  return request<Musician>(`/musician/profile?${query}`, { method: "POST" });
}
export const updateProfile = (data: ProfileInput) => request<Musician>("/musician/profile", { method: "PATCH", body: JSON.stringify(data) });

// HN-001-003 · Member directory and band invitations
export type Player = { user_id: number; display_name: string; city: string | null };
export type Candidate = Player & { same_city: boolean; primary: boolean; level: string };
export type SeatReply = {
  id: number; person: Player;
  status: "accepted" | "invited" | "applied" | "declined" | "cancelled" | "filled";
};
export type BandSeat = {
  id: number; instrument: string; instrument_id: string; member: Player | null; replies: SeatReply[];
};
export type BandDraft = {
  name: string; city: string; practice: string; purpose: string; venue: string; payment: string; instruments: string[];
};
export type Band = Omit<BandDraft, "instruments"> & {
  id: number; owner: Player; seats: BandSeat[]; closed: boolean;
};
export type BandScope = "open" | "fit" | "mine";
export type Decision = "accept" | "decline" | "cancel" | "leave";
type Result = { id: number; status: string };
export type Playing = { instrument_id: string; level: string; is_primary: boolean };
export const getPlaying = () => request<Playing[]>("/musician-instrument/me");
export const addPlaying = (instrument: string, level: string, primary: boolean) =>
  request<Playing>("/musician-instrument/?" + new URLSearchParams({ instrument_id: instrument, level, is_primary: String(primary) }), { method: "POST" });
export const removePlaying = (instrument: string) =>
  request("/musician-instrument/" + encodeURIComponent(instrument), { method: "DELETE" });
export const getBands = (scope: BandScope, page: number) =>
  request<Band[]>(`/bands/?scope=${scope}&page=${page}`);
export const newBand = (data: BandDraft) =>
  request<Result>("/bands/", { method: "POST", body: JSON.stringify(data) });
export const findPlayers = (band: number, seat: number) =>
  request<Candidate[]>(`/bands/${band}/seats/${seat}/candidates`);
export const joinBand = (band: number, seat: number) =>
  request<Result>(`/bands/${band}/seats/${seat}/apply`, { method: "POST" });
export const invitePlayer = (band: number, seat: number, user: number) =>
  request<Result>(`/bands/${band}/seats/${seat}/invite/${user}`, { method: "POST" });
export const respond = (band: number, reply: number, action: Decision) =>
  request<Result>(`/bands/${band}/replies/${reply}`, { method: "PUT", body: JSON.stringify({ action }) });
export const closeBand = (id: number) => request<Result>(`/bands/${id}/close`, { method: "PUT" });
