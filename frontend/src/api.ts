import type { Assignment, Evaluation, Event, MyProject, Project, TokenResponse, User, Winner } from "./types";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1";
const API_KEY = import.meta.env.VITE_API_KEY || "";

function decodePayload(token: string): { sub: string; role: User["role"] } {
  const payload = token.split(".")[1];
  return JSON.parse(atob(payload.replace(/-/g, "+").replace(/_/g, "/"))) as {
    sub: string;
    role: User["role"];
  };
}

export function getToken(): string | null {
  return localStorage.getItem("forgehub_token");
}

export function getStoredUser(): User | null {
  const raw = localStorage.getItem("forgehub_user");
  return raw ? (JSON.parse(raw) as User) : null;
}

export function setSession(token: string, user: User): void {
  localStorage.setItem("forgehub_token", token);
  localStorage.setItem("forgehub_user", JSON.stringify(user));
}

export function clearSession(): void {
  localStorage.removeItem("forgehub_token");
  localStorage.removeItem("forgehub_user");
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
  authenticated = true,
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("X-API-Key", API_KEY);
  if (options.body && !(options.body instanceof URLSearchParams)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (authenticated && token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch (error) {
    const reason = error instanceof Error ? ` (${error.message})` : "";
    throw new Error(`No se puede conectar con la API en ${API_URL}${reason}`);
  }
  if (response.status === 401) {
    clearSession();
    window.dispatchEvent(new Event("auth-expired"));
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    const detail = Array.isArray(body?.detail)
      ? body.detail.map((item) => (item as { msg?: string }).msg).join(", ")
      : body?.detail;
    throw new Error(typeof detail === "string" ? detail : `Error ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const form = new URLSearchParams({ username: email, password });
  return api<TokenResponse>("/auth/login", { method: "POST", body: form }, false);
}

export async function register(input: {
  name: string;
  email: string;
  phone?: string;
  password: string;
}): Promise<User> {
  return api<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify(input),
  }, false);
}

export function userFromToken(token: string): User["role"] {
  return decodePayload(token).role;
}

export const getEvents = () => api<Event[]>("/events");
export const getAdminEvents = () => api<Array<Event & { access_code: string }>>("/events/admin/list");
export const createEvent = (input: Omit<Event, "id">) =>
  api<Event>("/events", { method: "POST", body: JSON.stringify(input) });
export const updateEvent = (id: string, input: Omit<Event, "id">) =>
  api<Event>(`/events/${id}`, { method: "PUT", body: JSON.stringify(input) });
export const setEventStatus = (id: string, isActive: boolean) =>
  api<Event>(`/events/${id}/status?is_active=${isActive}`, { method: "PATCH" });
export const deleteEvent = (id: string) =>
  api<void>(`/events/${id}`, { method: "DELETE" });
export const getMyAssignment = (eventId: string) =>
  api<Assignment | null>(`/events/${eventId}/assignments/me`);
export const joinEvent = (accessCode: string) =>
  api<{ event: Event; assignment: Assignment }>("/events/join", {
    method: "POST",
    body: JSON.stringify({ access_code: accessCode }),
  });
export const uploadTopics = (eventId: string, topics: Array<{ name: string; slug: string; description?: string }>) =>
  api(`/events/${eventId}/topics`, { method: "POST", body: JSON.stringify(topics) });
export const getProjects = () => api<Project[]>("/projects");
export const getWinners = () => api<Winner[]>("/projects/winners");
export const getMyProjects = async () => {
  const projects = await api<Project[]>("/projects/mine");
  return Promise.all(
    projects.map(async (project): Promise<MyProject> => ({
      ...project,
      evaluations: await api<Evaluation[]>(`/projects/${project.id}/evaluations`),
    })),
  );
};
export const createProject = (input: {
  event_id: string;
  title: string;
  description: string;
  repository_url?: string;
  demo_url: string;
}) => api<Project>("/projects", { method: "POST", body: JSON.stringify(input) });
export const evaluateProject = (projectId: string, scores: Record<string, number>) =>
  api<Evaluation>(`/projects/${projectId}/evaluations`, {
    method: "POST",
    body: JSON.stringify(scores),
  });
