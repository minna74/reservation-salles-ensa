import { BrowserRouter, Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { AuthProvider, RequireAuth, useAuth } from "./auth";
import AddRoomPage from "./pages/AddRoomPage";
import AdminReservationsPage from "./pages/AdminReservationsPage";
import LoginPage from "./pages/LoginPage";
import MyReservationsPage from "./pages/MyReservationsPage";
import ReservePage from "./pages/ReservePage";
import "./App.css";

// Une page = une ou plusieurs user stories :
//   /connexion          → SCRUM-11 (se connecter, créer un compte)
//   /reserver           → SCRUM-1, SCRUM-4, SCRUM-5, SCRUM-36 (consulter : tout le monde ; réserver : connecté)
//   /mes-reservations   → SCRUM-12, SCRUM-13 (connecté)
//   /admin/salles       → SCRUM-14, SCRUM-15 (administrateur : ajouter, modifier, supprimer)
//   /admin/reservations → SCRUM-16 (administrateur)
function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <nav className="navbar">
      <div className="navbar-inner">
        <span className="brand">Réservation des salles</span>
        <div className="nav-links">
          <NavLink to="/reserver">Réserver</NavLink>
          {user && <NavLink to="/mes-reservations">Mes réservations</NavLink>}
          {isAdmin && <NavLink to="/admin/salles">Gérer les salles</NavLink>}
          {isAdmin && <NavLink to="/admin/reservations">Toutes les réservations</NavLink>}
          {user ? (
            <span className="nav-user">
              {user.full_name}
              <button type="button" className="link-button" onClick={() => { logout(); navigate("/connexion"); }}>
                Se déconnecter
              </button>
            </span>
          ) : (
            <NavLink to="/connexion">Se connecter</NavLink>
          )}
        </div>
      </div>
    </nav>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Navbar />
        <main className="page">
          <Routes>
            <Route path="/" element={<Navigate to="/reserver" replace />} />
            <Route path="/connexion" element={<LoginPage />} />
            <Route path="/reserver" element={<ReservePage />} />
            <Route path="/mes-reservations" element={<RequireAuth><MyReservationsPage /></RequireAuth>} />
            <Route path="/admin/salles" element={<RequireAuth admin><AddRoomPage /></RequireAuth>} />
            <Route path="/admin/reservations" element={<RequireAuth admin><AdminReservationsPage /></RequireAuth>} />
            <Route path="*" element={<Navigate to="/reserver" replace />} />
          </Routes>
        </main>
        <footer>Réservation des salles · ENSA Oujda</footer>
      </BrowserRouter>
    </AuthProvider>
  );
}