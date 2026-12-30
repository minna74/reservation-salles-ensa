// Appels à l'API FastAPI. Toutes les erreurs remontent avec un message lisible.
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const TOKEN_KEY = "reservation-salles.jeton";

// Jeton de connexion (SCRUM-11), conservé dans ce navigateur.
export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}
export function setToken(token) {
  try {
    localStorage.setItem(TOKEN_KEY, token);
  } catch {
    // Stockage indisponible : la session ne survivra pas à un rechargement.
  }
}
export function clearToken() {
  try {
    localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Rien à effacer.
  }
}

// Appelé quand l'API répond 401 alors qu'on était connecté (session expirée).
let onUnauthorized = () => {};
export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

function errorMessage(data, status) {
  const detail = data?.detail;
  if (typeof detail === "string") return detail;
  // Erreur de validation (422) : FastAPI renvoie une liste ; on garde les messages.
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg?.replace(/^Value error, /, "")).filter(Boolean).join(" ");
  }
  return `Une erreur est survenue (code ${status}).`;
}

async function request(path, options = {}) {
  const token = getToken();
  const response = await fetch(`${API_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
    ...options,
  });
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token && !path.startsWith("/auth/login")) onUnauthorized();
    const error = new Error(errorMessage(data, response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

export const api = {
  health: () => request("/health"),
  // SCRUM-11 : compte et connexion
  register: (payload) => request("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) => request("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  me: () => request("/auth/me"),
  // Salles et créneaux (publics)
  rooms: () => request("/rooms"),
  availability: (roomId, date) =>
    request(`/rooms/${roomId}/availability?date=${encodeURIComponent(date)}`),
  // SCRUM-14 : ajouter une salle (administrateur)
  createRoom: (payload) => request("/rooms", { method: "POST", body: JSON.stringify(payload) }),
  // SCRUM-15 : modifier ou supprimer une salle (administrateur)
  updateRoom: (id, payload) => request(`/rooms/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteRoom: (id) => request(`/rooms/${id}`, { method: "DELETE" }),
  // Réservations (connexion requise)
  createReservation: (payload) =>
    request("/reservations", { method: "POST", body: JSON.stringify(payload) }),
  myReservations: () => request("/reservations/me"),
  cancelReservation: (id) => request(`/reservations/${id}`, { method: "DELETE" }),
  // SCRUM-16 : toutes les réservations (administrateur), avec filtres facultatifs.
  allReservations: (filters = {}) => {
    const params = new URLSearchParams(
      Object.entries(filters).filter(([, value]) => value !== "" && value !== null && value !== undefined)
    );
    const query = params.toString();
    return request(`/admin/reservations${query ? `?${query}` : ""}`);
  },
};