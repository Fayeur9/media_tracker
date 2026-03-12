// Skeleton.jsx — Placeholders animés pour les états de chargement.
// Chaque variante reproduit la structure visuelle du composant réel,
// ce qui réduit le "layout shift" perçu par l'utilisateur pendant le fetch.
// SkeletonGrid et SkeletonActivityList génèrent automatiquement N copies
// sans avoir à répéter le JSX dans chaque page.

// Bloc générique : rectangle gris pulsé, dimensions contrôlées par className
export function SkeletonBlock({ className = '' }) {
  return <div className={`bg-gray-700 rounded animate-pulse ${className}`} />
}

// Imite la structure d'une carte de catalogue (poster + métadonnées)
export function SkeletonCard() {
  return (
    <div className="bg-gray-800 rounded-lg overflow-hidden border border-gray-700">
      <div className="flex">
        <SkeletonBlock className="w-[88px] h-32 flex-shrink-0 rounded-none" />
        <div className="p-3 flex-1 space-y-2">
          <SkeletonBlock className="h-4 w-3/4" />
          <SkeletonBlock className="h-3 w-1/3" />
          <div className="flex gap-1">
            <SkeletonBlock className="h-5 w-14" />
            <SkeletonBlock className="h-5 w-14" />
          </div>
          <SkeletonBlock className="h-3 w-1/4" />
        </div>
      </div>
    </div>
  )
}

// Imite la structure d'une carte de watchlist (poster + contrôles)
export function SkeletonWatchlistCard() {
  return (
    <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
      <div className="flex gap-3">
        <SkeletonBlock className="w-16 h-24 flex-shrink-0" />
        <div className="flex-1 space-y-2">
          <SkeletonBlock className="h-4 w-2/3" />
          <SkeletonBlock className="h-3 w-1/3" />
          <SkeletonBlock className="h-6 w-24" />
          <SkeletonBlock className="h-3 w-full" />
        </div>
      </div>
    </div>
  )
}

// Imite une ligne d'activité (avatar + texte + horodatage)
export function SkeletonActivity() {
  return (
    <div className="bg-gray-800 rounded-lg p-4 border-l-4 border-gray-700 flex items-center justify-between">
      <div className="flex items-center gap-3 flex-1">
        <SkeletonBlock className="w-8 h-8 rounded-full flex-shrink-0" />
        <div className="space-y-1 flex-1">
          <SkeletonBlock className="h-4 w-3/4" />
        </div>
      </div>
      <SkeletonBlock className="h-3 w-12" />
    </div>
  )
}

// Grille de N skeletons — type 'watchlist' ou 'card' adapte le layout
export function SkeletonGrid({ count = 6, type = 'card' }) {
  const Component = type === 'watchlist' ? SkeletonWatchlistCard : SkeletonCard
  const cols = type === 'watchlist'
    ? 'grid-cols-1 md:grid-cols-2'
    : 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3'

  return (
    <div className={`grid ${cols} gap-4`}>
      {Array.from({ length: count }, (_, i) => (
        <Component key={i} />
      ))}
    </div>
  )
}

// Liste de N skeletons d'activité
export function SkeletonActivityList({ count = 10 }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }, (_, i) => (
        <SkeletonActivity key={i} />
      ))}
    </div>
  )
}
