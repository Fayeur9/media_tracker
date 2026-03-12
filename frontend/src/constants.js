// constants.js — Constantes partagées entre les composants du frontend.
// Centraliser STATUS_CHOICES ici évite de dupliquer les valeurs dans chaque
// composant (WatchlistCard, WatchlistPage, filtres…) et garantit la cohérence
// avec les valeurs attendues par l'API backend.

// Statuts possibles d'une entrée dans la watchlist, dans l'ordre d'affichage
export const STATUS_CHOICES = [
  { value: 'plan_to_watch', label: 'À voir' },
  { value: 'watching', label: 'En cours' },
  { value: 'completed', label: 'Terminé' },
  { value: 'on_hold', label: 'En pause' },
  { value: 'dropped', label: 'Abandonné' },
]
