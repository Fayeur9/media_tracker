// EmptyState.jsx — Affichage d'état vide pour les listes sans résultats.
// Centralise le style de ce cas de figure pour garantir une cohérence visuelle
// sur toutes les pages (watchlist vide, aucun ami, etc.).

export default function EmptyState({ message = 'Aucune donnée.' }) {
  return (
    <div className="text-center py-12 text-gray-500">
      <p className="text-lg">{message}</p>
    </div>
  )
}
