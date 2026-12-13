import { useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

// Page de vérification : elle confirme que React, l'API et la base se parlent.
export default function App() {
  const [api, setApi] = useState("vérification...");
  const [db, setDb] = useState("vérification...");

  useEffect(() => {
    fetch(`${API}/health`)
      .then((r) => r.json())
      .then((d) => setApi(d.status))
      .catch(() => setApi("injoignable"));
    fetch(`${API}/health/db`)
      .then((r) => r.json())
      .then((d) => setDb(d.database))
      .catch(() => setDb("injoignable"));
  }, []);

  return (
    <main style={{ fontFamily: "sans-serif", padding: 24 }}>
      <h1>Réservation des salles</h1>
      <p>Application React : ok</p>
      <p>API FastAPI : {api}</p>
      <p>Base PostgreSQL : {db}</p>
    </main>
  );
}
