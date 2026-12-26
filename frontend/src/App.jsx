import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import "./App.css";

// Date du jour au format AAAA-MM-JJ, en heure locale (toISOString donnerait l'heure UTC).
function localDate(offsetDays = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${month}-${day}`;
}

const hhmm = (value) => value.slice(0, 5);
const STATUS_LABEL = { free: "Libre", occupied: "Occupé", past: "Passé" };

export default function App() {
  const [rooms, setRooms] = useState([]);
  const [roomId, setRoomId] = useState("");
  const [date, setDate] = useState(localDate(1));
  const [slots, setSlots] = useState([]);
  // Sélection d'une plage : indice du créneau de début et indice du créneau de fin (inclus).
  const [range, setRange] = useState(null);
  const [userName, setUserName] = useState("");
  const [searchedName, setSearchedName] = useState("");
  const [purpose, setPurpose] = useState("");
  const [reservations, setReservations] = useState([]);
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

  async function loadReservations(name = searchedName) {
    if (name.trim().length < 2) {
      setReservations([]);
      return;
    }
    try {
      setReservations(await api.myReservations(name.trim()));
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    loadRooms();
  }, []);

  useEffect(() => {
    loadAvailability();
  }, [roomId, date]);

  // On attend que la personne ait fini de taper son nom avant d'interroger l'API.
  useEffect(() => {
    const timer = setTimeout(() => setSearchedName(userName), 400);
    return () => clearTimeout(timer);
  }, [userName]);

  useEffect(() => {
    loadReservations(searchedName);
  }, [searchedName]);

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
        user_name: userName.trim(),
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
    await loadReservations(userName);
  }

  // SCRUM-13 : annuler une réservation
  async function handleCancel(id) {
    if (!window.confirm("Voulez-vous vraiment annuler cette réservation ?")) return;
    clearAlerts();
    try {
      await api.cancelReservation(id);
      setMessage("Réservation annulée. Le créneau est de nouveau disponible.");
    } catch (e) {
      setError(e.message);
    }
    await loadAvailability();
    await loadReservations(userName);
  }

  return (
    <main className="page">
      <header className="header">
        <h1>Réservation des salles</h1>
        <p className="subtitle">Consultez les salles libres et réservez un créneau.</p>
      </header>

      {error && (
        <div className={`alert error ${conflict ? "conflict" : ""}`} role="alert">
          {conflict && <strong>Créneau indisponible. </strong>}
          {error}
          {conflict && <span className="alert-hint">Les créneaux ont été mis à jour : choisissez-en un autre.</span>}
        </div>
      )}
      {message && <div className="alert success" role="status">{message}</div>}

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
              <label>
                Votre nom
                <input value={userName} onChange={(e) => setUserName(e.target.value)} required minLength={2}
                  placeholder="Ex. Fatima Joubir" />
              </label>
              <label>
                Motif
                <input value={purpose} onChange={(e) => setPurpose(e.target.value)} required minLength={2}
                  placeholder="Ex. Travail de groupe" />
              </label>
              <button className="primary" type="submit" disabled={!range}>
                Confirmer la réservation
              </button>
            </form>
          </div>
        )}
      </section>

      <section className="panel">
        <h2>3. Mes réservations</h2>
        <p className="hint">Tapez votre nom dans « Votre réservation » pour retrouver vos réservations.</p>
        {searchedName.trim().length < 2 ? null : reservations.length === 0 ? (
          <p>Aucune réservation pour {searchedName.trim()}.</p>
        ) : (
          <div className="reservation-list">
            {reservations.map((r) => (
              <article className={`reservation ${r.status}`} key={r.id}>
                <div>
                  <strong>{roomName(r.room_id)} · {r.reservation_date}</strong>
                  <span>{hhmm(r.start_time)} – {hhmm(r.end_time)} · {r.purpose}</span>
                  <small>{r.status === "confirmed" ? "Confirmée" : "Annulée"}</small>
                </div>
                {r.status === "confirmed" && (
                  <button type="button" className="danger" onClick={() => handleCancel(r.id)}>
                    Annuler
                  </button>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      <footer>Réservation des salles · ENSA Oujda</footer>
    </main>
  );
}
