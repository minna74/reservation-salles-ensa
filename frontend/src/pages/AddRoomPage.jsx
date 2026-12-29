import { useEffect, useState } from "react";
import { api } from "../api";

const EMPTY = { name: "", capacity: "", location: "", equipment: "" };

// Page « Ajouter une salle » (administrateur) : SCRUM-14.
export default function AddRoomPage() {
  const [form, setForm] = useState(EMPTY);
  const [rooms, setRooms] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadRooms = () => api.rooms().then(setRooms).catch((e) => setError(e.message));
  useEffect(() => {
    loadRooms();
  }, []);

  const setField = (name) => (event) => setForm((current) => ({ ...current, [name]: event.target.value }));

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    setBusy(true);
    try {
      const room = await api.createRoom({
        name: form.name.trim(),
        capacity: Number(form.capacity),
        location: form.location.trim(),
        equipment: form.equipment.trim(),
      });
      setMessage(`Salle « ${room.name} » ajoutée au catalogue.`);
      setForm(EMPTY);
      await loadRooms();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="header">
        <h1>Ajouter une salle</h1>
        <p className="subtitle">Vue administrateur : tenir le catalogue des salles à jour.</p>
      </header>
      {error && <div className="alert error" role="alert">{error}</div>}
      {message && <div className="alert success" role="status">{message}</div>}
      <section className="panel">
        <h2>Nouvelle salle</h2>
        <form className="form-grid two-columns" onSubmit={handleSubmit}>
          <label>
            Nom de la salle
            <input value={form.name} onChange={setField("name")} required minLength={2} maxLength={120}
              placeholder="Ex. Salle C301" />
          </label>
          <label>
            Capacité (places)
            <input type="number" min={1} max={1000} value={form.capacity} onChange={setField("capacity")}
              required placeholder="Ex. 40" />
          </label>
          <label>
            Emplacement
            <input value={form.location} onChange={setField("location")} required minLength={2} maxLength={160}
              placeholder="Ex. Bâtiment C, 3e étage" />
          </label>
          <label>
            Équipements (facultatif)
            <input value={form.equipment} onChange={setField("equipment")} maxLength={500}
              placeholder="Ex. Vidéoprojecteur, tableau" />
          </label>
          <button className="primary" type="submit" disabled={busy}>
            {busy ? "Ajout en cours…" : "Ajouter la salle"}
          </button>
        </form>
      </section>
      <section className="panel">
        <h2>Salles du catalogue ({rooms.length})</h2>
        <div className="table-wrap">
          <table className="admin-table">
            <thead>
              <tr><th>Nom</th><th>Capacité</th><th>Emplacement</th><th>Équipements</th></tr>
            </thead>
            <tbody>
              {rooms.map((room) => (
                <tr key={room.id}>
                  <td>{room.name}</td>
                  <td>{room.capacity}</td>
                  <td>{room.location}</td>
                  <td>{room.equipment || "non précisés"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}