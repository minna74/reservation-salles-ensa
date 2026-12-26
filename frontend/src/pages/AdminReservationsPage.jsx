import { useEffect, useState } from "react";
import { api } from "../api";
import { hhmm } from "../utils";

const STATUS_LABEL = { confirmed: "Confirmée", cancelled: "Annulée" };

// Page « Toutes les réservations » (administrateur) : SCRUM-16.
// À protéger quand la connexion (SCRUM-11) et le rôle administrateur (SCRUM-14) existeront.
export default function AdminReservationsPage() {
  const [rooms, setRooms] = useState([]);
  const [filters, setFilters] = useState({ room_id: "", reservation_date: "", status: "" });
  const [reservations, setReservations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api.rooms().then(setRooms).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    api.allReservations(filters)
      .then(setReservations)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [filters]);

  const setFilter = (name) => (event) => setFilters((current) => ({ ...current, [name]: event.target.value }));
  const hasFilters = Object.values(filters).some((value) => value !== "");
  const confirmedCount = reservations.filter((r) => r.status === "confirmed").length;

  return (
    <>
      <header className="header">
        <h1>Toutes les réservations</h1>
        <p className="subtitle">Vue administrateur : toutes les réservations de toutes les salles.</p>
      </header>

      {error && <div className="alert error" role="alert">{error}</div>}

      <section className="panel">
        <div className="admin-filters">
          <label>
            Salle
            <select value={filters.room_id} onChange={setFilter("room_id")}>
              <option value="">Toutes les salles</option>
              {rooms.map((room) => (
                <option key={room.id} value={room.id}>{room.name}</option>
              ))}
            </select>
          </label>
          <label>
            Date
            <input type="date" value={filters.reservation_date} onChange={setFilter("reservation_date")} />
          </label>
          <label>
            Statut
            <select value={filters.status} onChange={setFilter("status")}>
              <option value="">Tous</option>
              <option value="confirmed">Confirmées</option>
              <option value="cancelled">Annulées</option>
            </select>
          </label>
          <button
            type="button"
            className="secondary"
            disabled={!hasFilters}
            onClick={() => setFilters({ room_id: "", reservation_date: "", status: "" })}
          >
            Réinitialiser
          </button>
        </div>
      </section>

      <section className="panel">
        <div className="section-title">
          <h2>
            {reservations.length} réservation{reservations.length > 1 ? "s" : ""}
          </h2>
          <span className="hint">{confirmedCount} confirmée{confirmedCount > 1 ? "s" : ""}</span>
        </div>

        {loading ? (
          <p className="hint">Chargement…</p>
        ) : reservations.length === 0 ? (
          <p className="hint">
            {hasFilters ? "Aucune réservation ne correspond à ces filtres." : "Aucune réservation pour le moment."}
          </p>
        ) : (
          <div className="table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Horaire</th>
                  <th>Salle</th>
                  <th>Réservé par</th>
                  <th>Motif</th>
                  <th>Statut</th>
                </tr>
              </thead>
              <tbody>
                {reservations.map((r) => (
                  <tr key={r.id} className={r.status}>
                    <td>{r.reservation_date}</td>
                    <td className="nowrap">{hhmm(r.start_time)} – {hhmm(r.end_time)}</td>
                    <td>{r.room_name}</td>
                    <td>{r.user_name}</td>
                    <td>{r.purpose}</td>
                    <td><span className={`badge ${r.status}`}>{STATUS_LABEL[r.status] || r.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
