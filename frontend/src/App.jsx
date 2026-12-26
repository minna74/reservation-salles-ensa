import { BrowserRouter, Navigate, NavLink, Route, Routes } from "react-router-dom";
import AdminReservationsPage from "./pages/AdminReservationsPage";
import MyReservationsPage from "./pages/MyReservationsPage";
import ReservePage from "./pages/ReservePage";
import "./App.css";

// Une page = une ou plusieurs user stories :
//   /reserver          → SCRUM-1, SCRUM-4, SCRUM-5, SCRUM-36
//   /mes-reservations  → SCRUM-12, SCRUM-13
//   /admin/reservations → SCRUM-16
// À venir : /connexion (SCRUM-11, page d'accueil), /admin/salles (SCRUM-14, 15).
export default function App() {
  return (
    <BrowserRouter>
      <nav className="navbar">
        <div className="navbar-inner">
          <span className="brand">Réservation des salles</span>
          <div className="nav-links">
            <NavLink to="/reserver">Réserver</NavLink>
            <NavLink to="/mes-reservations">Mes réservations</NavLink>
            <NavLink to="/admin/reservations">Toutes les réservations</NavLink>
          </div>
        </div>
      </nav>
      <main className="page">
        <Routes>
          {/* Quand la connexion (SCRUM-11) existera, « / » affichera la page de connexion. */}
          <Route path="/" element={<Navigate to="/reserver" replace />} />
          <Route path="/reserver" element={<ReservePage />} />
          <Route path="/mes-reservations" element={<MyReservationsPage />} />
          <Route path="/admin/reservations" element={<AdminReservationsPage />} />
          <Route path="*" element={<Navigate to="/reserver" replace />} />
        </Routes>
      </main>
      <footer>Réservation des salles · ENSA Oujda</footer>
    </BrowserRouter>
  );
}
