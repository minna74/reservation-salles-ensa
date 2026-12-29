import { createContext, useContext, useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { api, clearToken, getToken, setToken, setUnauthorizedHandler } from "./api";

// Contexte de connexion (SCRUM-11) : qui est connecté, et comment se connecter ou se déconnecter.
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearToken();
      setUser(null);
    });
    if (!getToken()) {
      setReady(true);
      return;
    }
    api.me()
      .then(setUser)
      .catch(() => clearToken())
      .finally(() => setReady(true));
  }, []);

  async function authenticate(request) {
    const data = await request();
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  }

  const value = {
    user,
    ready,
    isAdmin: user?.role === "admin",
    login: (email, password) => authenticate(() => api.login({ email, password })),
    register: (full_name, email, password) =>
      authenticate(() => api.register({ full_name, email, password })),
    logout: () => {
      clearToken();
      setUser(null);
    },
  };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}

// Protège une page : redirige vers la connexion, ou refuse l'accès si le rôle ne convient pas.
export function RequireAuth({ admin = false, children }) {
  const { user, ready } = useAuth();
  const location = useLocation();
  if (!ready) return <p className="hint">Chargement…</p>;
  if (!user) return <Navigate to="/connexion" replace state={{ from: location.pathname }} />;
  if (admin && user.role !== "admin") {
    return (
      <div className="alert error" role="alert">
        Cette page est réservée à l'administrateur.
      </div>
    );
  }
  return children;
}