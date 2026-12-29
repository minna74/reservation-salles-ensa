import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { hhmm, localDate } from "../utils";

// Page « Réserver une salle » : SCRUM-1 (salles), SCRUM-4 (créneaux), SCRUM-5 (réserver),
// SCRUM-36 (message de refus quand le créneau vient d'être pris).
// Tout le monde peut consulter les créneaux ; réserver demande une connexion (SCRUM-11),
// et la réservation est faite au nom de la personne connectée.
export default function ReservePage() {
  const { user } = useAuth();
  const [rooms, setRooms] = useState([]);
  const [roomId, setRoomId] = useState("");
  const [date, setDate] = useState(localDate(1));
  const [slots, setSlots] = useState([]);
  // Sélection d'une plage : indice du créneau de début et indice du créneau de fin (inclus).
  const [range, setRange] = useState(null);
  const [purpose, setPurpose] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [conflict, setConflict] = useState(false);

  const selectedRoom = useMemo(
    () => rooms.find((room) => String(room.id) === String(roomId)),
    [rooms, roomId]
  );

  // Une réservation peut couvrir plusieurs créneaux libres qui se suivent (ex. 09:00 – 12:00).
  const startSlot = range ? slots[range.start] : null;
  const endSlot = range ? slots[range.end] : null;
  const inSelection = (index) => range !== null && index >= range.start && index <= range.end;
  const allFree = (from, to) => slots.slice(from, to + 1).every((slot) => slot.status === "free");

  // Les créneaux qui se suivent avec la même réservation forment un seul bloc sur la frise.
  const blocks = useMemo(() => {
    const result = [];
    slots.forEach((slot, index) => {
      const last = result[result.length - 1];
      const sameBooking = last && slot.status === "occupied" && last.status === "occupied"
        && last.reservationId === slot.reservation_id;
      const samePast = last && slot.status === "past" && last.status === "past";
      if (sameBooking || samePast) {
        last.end = index;
      } else {
        result.push({ status: slot.status, start: index, end: index, reservationId: slot.reservation_id });
      }
    });
    return result;
  }, [slots]);

  // 1er clic : heure de début. 2e clic plus tard dans la journée : heure de fin.
  function clickSlot(index) {
    clearAlerts();
    if (range && range.start === range.end && index > range.start && allFree(range.start, index)) {
      setRange({ start: range.start, end: index });
    } else {
      setRange({ start: index, end: index });
    }
  }

  function changeEnd(index) {
    if (range && index >= range.start && allFree(range.start, index)) setRange({ start: range.start, end: index });
  }

  // Heures de fin possibles : jusqu'au prochain créneau occupé ou passé.
  const endOptions = useMemo(() => {
    if (!range) return [];
    const options = [];
    for (let i = range.start; i < slots.length && slots[i].status === "free"; i += 1) options.push(i);
    return options;
  }, [slots, range]);

  const roomName = (id) => rooms.find((room) => room.id === id)?.name || `Salle #${id}`;

  function clearAlerts() {
    setError("");
    setMessage("");
    setConflict(false);
  }

  // SCRUM-1 : liste des salles
  async function loadRooms() {
    try {
      const data = await api.rooms();
      setRooms(data);
      if (data.length) setRoomId((current) => current || String(data[0].id));
    } catch (e) {
      setError(e.message);
    }
  }

  // SCRUM-4 : créneaux de la salle pour la date choisie
  async function loadAvailability() {
    if (!roomId || !date) return;
    try {
      setSlots(await api.availability(roomId, date));
      setRange(null);
    } catch (e) {
      setSlots([]);
      setError(e.message);
    }
  }

  useEffect(() => {
    loadRooms();
  }, []);

  useEffect(() => {
    loadAvailability();
  }, [roomId, date]);

  // SCRUM-5 : réserver le créneau choisi ; SCRUM-36 : message clair si le créneau est déjà pris
  async function handleBooking(event) {
    event.preventDefault();
    clearAlerts();
    if (!range) {
      setError("Choisissez d'abord un créneau libre.");
      return;
    }
    try {
      const result = await api.createReservation({
        room_id: Number(roomId),
        reservation_date: date,
        start_time: startSlot.start_time,
        end_time: endSlot.end_time,
        purpose: purpose.trim(),
      });
      setMessage(
        `Réservation confirmée : ${roomName(result.room_id)}, le ${result.reservation_date}, ` +
          `de ${hhmm(result.start_time)} à ${hhmm(result.end_time)}.`
      );
      setPurpose("");
    } catch (e) {
      // 409 : quelqu'un a réservé ce créneau entre-temps (SCRUM-6).
      setConflict(e.status === 409);
      setError(e.message);
    }
    await loadAvailability();
  }

  return (
    <>
      <header className="header">
        <h1>Réserver une salle</h1>
        <p className="subtitle">Consultez les salles libres et réservez un créneau.</p>
      </header>

      {error && (
        <div className={`alert error ${conflict ? "conflict" : ""}`} role="alert">
          {conflict && <strong>Créneau indisponible. </strong>}
          {error}
          {conflict && <span className="alert-hint">Les créneaux ont été mis à jour : choisissez-en un autre.</span>}
        </div>
      )}
      {message && (
        <div className="alert success" role="status">
          {message} <Link to="/mes-reservations">Voir mes réservations</Link>
        </div>
      )}

      <section className="panel">
        <h2>1. Choisir une salle et une date</h2>
        {rooms.length === 0 ? (
          <p className="hint">Aucune salle disponible pour le moment.</p>
        ) : (
          <div className="filters">
            <label>
              Salle
              <select value={roomId} onChange={(e) => { clearAlerts(); setRoomId(e.target.value); }}>
                {rooms.map((room) => (
                  <option key={room.id} value={room.id}>
                    {room.name} · {room.capacity} places
                  </option>
                ))}
              </select>
            </label>
            <label>
              Date
              <input
                type="date"
                min={localDate(0)}
                value={date}
                onChange={(e) => { clearAlerts(); setDate(e.target.value); }}
              />
            </label>
          </div>
        )}
        {selectedRoom && (
          <p className="room-info">
            {selectedRoom.location} · Équipements : {selectedRoom.equipment || "non précisés"}
          </p>
        )}
      </section>

      <section className="panel">
        <div className="section-title">
          <h2>2. Choisir l'horaire</h2>
          <div className="legend">
            <span className="dot free" /> Libre <span className="dot busy" /> Réservé
            <span className="dot past" /> Passé
          </div>
        </div>

        {slots.length === 0 ? (
          <p className="hint">Aucun créneau à afficher pour cette date.</p>
        ) : (
          <div className="schedule">
            <div className="agenda" style={{ gridTemplateRows: `repeat(${slots.length}, 48px)` }}>
              {slots.map((slot, index) => (
                <span key={`h-${slot.start_time}`} className="agenda-hour" style={{ gridRow: index + 1 }}>
                  {hhmm(slot.start_time)}
                </span>
              ))}
              {blocks.map((block) => {
                const from = slots[block.start];
                const to = slots[block.end];
                const rows = { gridRow: `${block.start + 1} / ${block.end + 2}` };
                if (block.status !== "free") {
                  return (
                    <div key={from.start_time} className={`agenda-block ${block.status}`} style={rows}>
                      <strong>{block.status === "occupied" ? "Réservé" : "Passé"}</strong>
                      <span>{hhmm(from.start_time)} – {hhmm(to.end_time)}</span>
                    </div>
                  );
                }
                const selected = inSelection(block.start);
                const isStart = range && block.start === range.start;
                return (
                  <button
                    key={from.start_time}
                    type="button"
                    style={rows}
                    className={`agenda-block free ${selected ? "selected" : ""} ${
                      selected && range.start !== range.end ? (isStart ? "range-start" : block.start === range.end ? "range-end" : "range-mid") : ""}`}
                    onClick={() => clickSlot(block.start)}
                  >
                    {selected ? (
                      isStart ? <strong>{hhmm(startSlot.start_time)} – {hhmm(endSlot.end_time)}</strong> : null
                    ) : (
                      <span>Libre · {hhmm(from.start_time)} – {hhmm(to.end_time)}</span>
                    )}
                  </button>
                );
              })}
            </div>

            <form className="booking-card" onSubmit={handleBooking}>
              <h3>Votre réservation</h3>
              {range ? (
                <>
                  <p className="booking-summary">
                    <strong>{hhmm(startSlot.start_time)} – {hhmm(endSlot.end_time)}</strong>
                    <span>{range.end - range.start + 1} h · {selectedRoom?.name}</span>
                  </p>
                  <label>
                    Heure de fin
                    <select value={range.end} onChange={(e) => changeEnd(Number(e.target.value))}>
                      {endOptions.map((index) => (
                        <option key={index} value={index}>{hhmm(slots[index].end_time)}</option>
                      ))}
                    </select>
                  </label>
                </>
              ) : (
                <p className="hint">
                  {slots.every((slot) => slot.status !== "free")
                    ? "Aucun créneau libre pour cette date."
                    : "Cliquez sur une heure libre dans l'agenda, puis sur l'heure de fin."}
                </p>
              )}
              {user ? (
                <p className="booked-by">Réservation au nom de <strong>{user.full_name}</strong></p>
              ) : (
                <p className="alert error" role="status">
                  Vous devez être connecté pour réserver. <Link to="/connexion" state={{ from: "/reserver" }}>Se connecter</Link>
                </p>
              )}
              <label>
                Motif
                <input value={purpose} onChange={(e) => setPurpose(e.target.value)} required minLength={2}
                  placeholder="Ex. Conférence" />
              </label>
              <button className="primary" type="submit" disabled={!range || !user}>
                Confirmer la réservation
              </button>
            </form>
          </div>
        )}
      </section>
    </>
  );
}