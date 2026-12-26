// Petites fonctions partagées par les pages.

// Date du jour au format AAAA-MM-JJ, en heure locale (toISOString donnerait l'heure UTC).
export function localDate(offsetDays = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${month}-${day}`;
}

export const hhmm = (value) => value.slice(0, 5);

// En attendant la connexion (SCRUM-11), on retient le nom saisi sur ce navigateur
// pour pré-remplir « Mes réservations ».
const NAME_KEY = "reservation-salles.nom";

export function loadSavedName() {
  try {
    return localStorage.getItem(NAME_KEY) || "";
  } catch {
    return "";
  }
}

export function saveName(name) {
  try {
    localStorage.setItem(NAME_KEY, name);
  } catch {
    // Stockage indisponible : on continue sans retenir le nom.
  }
}
