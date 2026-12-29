import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { hhmm } from "../utils";

// Page « Mes réservations » : SCRUM-12 (consulter mes réservations), SCRUM-13 (annuler).
// Elle est réservée aux utilisateurs connectés : l'API ne renvoie que leurs réservations.
export default function MyReservationsPage() {
  const [rooms, setRooms] = useState([]);
  const [reservations, setReservations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const roomName = (id) => rooms.find((room) => room.id === id)?.name || `Salle #${id}`;

  async function loadReservations() {
    try {
      setReservations(await api.myReservations());
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    api.rooms().then(setRooms).catch((e) => setError(e.message));
    loadReservations();
  }, []);

  async function handleCancel(id) {
    if (!window.confirm("Voulez-vous vraiment annuler cette réservation ?")) return;
    setError("");
    setMessage("");
    try {
      await api.cancelReservation(id);
      setMessage("Réservation annulée. Le créneau est de nouveau disponible.");
    } catch (e) {
      setError(e.message);
    }
    await loadReservations();
  }

  const upcoming = reservations.filter((r) => r.status === "confirmed");
  const cancelled = reservations.filter((r) => r.status !== "confirmed");

  return (
    <>
      <header className="header">
        <h1>Mes réservations</h1>
        <p className="subtitle">Retrouvez vos réservations et annulez celles dont vous n'avez plus besoin.</p>
      </header>
      {error && <div className="alert error" role="alert">{error}</div>}
      {message && <div className="alert success" role="status">{message}</div>}
      {!loading && (
        <section className="panel">
          <h2>Réservations confirmées</h2>
          {upcoming.length === 0 ? (
            <p className="hint">
              Vous n'avez aucune réservation confirmée. <Link to="/reserver">Réserver une salle</Link>
            </p>
          ) : (
            <div className="reservation-list">
              {upcoming.map((r) => (
                <article className="reservation confirmed" key={r.id}>
                  <div>
                    <strong>{roomName(r.room_id)} · {r.reservation_date}</strong>
                    <span>{hhmm(r.start_time)} – {hhmm(r.end_time)} · {r.purpose}</span>
                  </div>
                  <button type="button" className="danger" onClick={() => handleCancel(r.id)}>
                    Annuler
                  </button>
                </article>
              ))}
            </div>
          )}
          {cancelled.length > 0 && (
            <>
              <h2 className="sub-title">Réservations annulées</h2>
              <div className="reservation-list">
                {cancelled.map((r) => (
                  <article className="reservation cancelled" key={r.id}>
                    <div>
                      <strong>{roomName(r.room_id)} · {r.reservation_date}</strong>
                      <span>{hhmm(r.start_time)} – {hhmm(r.end_time)} · {r.purpose}</span>
                    </div>
                  </article>
                ))}
              </div>
            </>
          )}
        </section>
      )}
    </>
  );
}