import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

// Page « Se connecter » / « Créer un compte » : SCRUM-11.
export default function LoginPage() {
  const { user, login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const destination = location.state?.from || "/reserver";

  if (user) return <Navigate to={destination} replace />;

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") await login(email.trim(), password);
      else await register(fullName.trim(), email.trim(), password);
      navigate(destination, { replace: true });
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const switchMode = (next) => {
    setMode(next);
    setError("");
  };

  return (
    <>
      <header className="header">
        <h1>{mode === "login" ? "Se connecter" : "Créer un compte"}</h1>
        <p className="subtitle">Connectez-vous pour réserver une salle et gérer vos réservations.</p>
      </header>
      <section className="panel auth-card">
        <div className="tabs" role="tablist">
          <button type="button" role="tab" aria-selected={mode === "login"}
            className={`tab ${mode === "login" ? "active" : ""}`} onClick={() => switchMode("login")}>
            Connexion
          </button>
          <button type="button" role="tab" aria-selected={mode === "register"}
            className={`tab ${mode === "register" ? "active" : ""}`} onClick={() => switchMode("register")}>
            Créer un compte
          </button>
        </div>
        {error && <div className="alert error" role="alert">{error}</div>}
        <form className="form-grid" onSubmit={handleSubmit}>
          {mode === "register" && (
            <label>
              Nom complet
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} required minLength={2}
                maxLength={120} placeholder="Ex. Fatima Joubir" autoComplete="name" />
            </label>
          )}
          <label>
            Adresse e-mail
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required
              placeholder="vous@exemple.com" autoComplete="email" />
          </label>
          <label>
            Mot de passe
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
              minLength={mode === "register" ? 8 : undefined}
              autoComplete={mode === "login" ? "current-password" : "new-password"} />
            {mode === "register" && <small className="hint">8 caractères minimum.</small>}
          </label>
          <button className="primary" type="submit" disabled={busy}>
            {busy ? "Patientez…" : mode === "login" ? "Se connecter" : "Créer mon compte"}
          </button>
        </form>
      </section>
    </>
  );
}