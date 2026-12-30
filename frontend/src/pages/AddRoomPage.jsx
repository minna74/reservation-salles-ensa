import { useEffect, useState } from "react";
import { api } from "../api";

const EMPTY = { name: "", capacity: "", location: "", equipment: "" };

// Page « Gérer les salles » (administrateur) : ajouter (SCRUM-14), modifier et supprimer (SCRUM-15).
export default function AddRoomPage() {
  const [form, setForm] = useState(EMPTY);
  const [rooms, setRooms] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState(EMPTY);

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

  const setEditField = (name) => (event) =>
    setEditForm((current) => ({ ...current, [name]: event.target.value }));

  function startEdit(room) {
    setError("");
    setMessage("");
    setEditingId(room.id);
    setEditForm({
      name: room.name,
      capacity: String(room.capacity),
      location: room.location,
      equipment: room.equipment || "",
    });
  }

  async function saveEdit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      const room = await api.updateRoom(editingId, {
        name: editForm.name.trim(),
        capacity: Number(editForm.capacity),
        location: editForm.location.trim(),
        equipment: editForm.equipment.trim(),
      });
      setMessage(`Salle « ${room.name} » modifiée.`);
      setEditingId(null);
      await loadRooms();
    } catch (e) {
      setError(e.message);
    }
  }

  async function removeRoom(room) {
    setError("");
    setMessage("");
    if (!window.confirm(`Supprimer la salle « ${room.name} » du catalogue ?`)) return;
    try {
      await api.deleteRoom(room.id);
      setMessage(`Salle « ${room.name} » supprimée du catalogue.`);
      if (editingId === room.id) setEditingId(null);
      await loadRooms();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <header className="header">
        <h1>Gérer les salles</h1>
        <p className="subtitle">Vue administrateur : ajouter, modifier ou supprimer les salles du catalogue.</p>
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
              <tr><th>Nom</th><th>Capacité</th><th>Emplacement</th><th>Équipements</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {rooms.map((room) =>
                editingId === room.id ? (
                  <tr key={room.id} className="editing-row">
                    <td><input aria-label="Nom" value={editForm.name} onChange={setEditField("name")} required minLength={2} maxLength={120} /></td>
                    <td><input aria-label="Capacité" type="number" min={1} max={1000} value={editForm.capacity} onChange={setEditField("capacity")} required /></td>
                    <td><input aria-label="Emplacement" value={editForm.location} onChange={setEditField("location")} required minLength={2} maxLength={160} /></td>
                    <td><input aria-label="Équipements" value={editForm.equipment} onChange={setEditField("equipment")} maxLength={500} /></td>
                    <td className="row-actions">
                      <button type="button" className="primary small" onClick={saveEdit}>Enregistrer</button>
                      <button type="button" className="secondary small" onClick={() => setEditingId(null)}>Annuler</button>
                    </td>
                  </tr>
                ) : (
                  <tr key={room.id}>
                    <td>{room.name}</td>
                    <td>{room.capacity}</td>
                    <td>{room.location}</td>
                    <td>{room.equipment || "non précisés"}</td>
                    <td className="row-actions">
                      <button type="button" className="secondary small" onClick={() => startEdit(room)}>Modifier</button>
                      <button type="button" className="danger small" onClick={() => removeRoom(room)}>Supprimer</button>
                    </td>
                  </tr>
                )
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}