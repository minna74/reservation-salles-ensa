// Appels à l'API FastAPI. Toutes les erreurs remontent avec un message lisible.
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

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
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(errorMessage(data, response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

export const api = {
  health: () => request("/health"),
  rooms: () => request("/rooms"),
  availability: (roomId, date) =>
    request(`/rooms/${roomId}/availability?date=${encodeURIComponent(date)}`),
  createReservation: (payload) =>
    request("/reservations", { method: "POST", body: JSON.stringify(payload) }),
  myReservations: (userName) =>
    request(`/reservations?user_name=${encodeURIComponent(userName)}`),
  // SCRUM-16 : toutes les réservations (administrateur), avec filtres facultatifs.
  allReservations: (filters = {}) => {
    const params = new URLSearchParams(
      Object.entries(filters).filter(([, value]) => value !== "" && value !== null && value !== undefined)
    );
    const query = params.toString();
    return request(`/admin/reservations${query ? `?${query}` : ""}`);
  },
  cancelReservation: (id) => request(`/reservations/${id}`, { method: "DELETE" }),
};
