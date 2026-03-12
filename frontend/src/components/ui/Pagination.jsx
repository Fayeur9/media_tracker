// Pagination.jsx — Contrôle de navigation entre pages.
// L'algorithme de fenêtrage (delta=1) n'affiche que les pages proches de la page
// courante et insère des "..." pour éviter une liste trop longue sur les grands
// catalogues. La première et la dernière page sont toujours visibles.

export default function Pagination({ page, totalPages, onPageChange }) {
  // Inutile de rendre la pagination s'il n'y a qu'une seule page
  if (totalPages <= 1) return null

  // Construit la liste de pages à afficher avec ellipses si nécessaire
  function getPages() {
    const pages = []
    const delta = 1 // nombre de pages affichées de chaque côté de la page courante

    const left = Math.max(2, page - delta)
    const right = Math.min(totalPages - 1, page + delta)

    pages.push(1)
    if (left > 2) pages.push('...')
    for (let i = left; i <= right; i++) pages.push(i)
    if (right < totalPages - 1) pages.push('...')
    if (totalPages > 1) pages.push(totalPages)

    return pages
  }

  return (
    <div className="flex items-center justify-center gap-1 mt-6">
      <button
        onClick={() => onPageChange(page - 1)}
        disabled={page <= 1}
        className="px-3 py-1.5 rounded text-sm bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
      >
        &larr;
      </button>

      {getPages().map((p, i) =>
        p === '...' ? (
          <span key={`dots-${i}`} className="px-2 text-gray-500 text-sm">...</span>
        ) : (
          <button
            key={p}
            onClick={() => onPageChange(p)}
            className={`px-3 py-1.5 rounded text-sm transition-colors ${
              p === page
                ? 'bg-cyan-600 text-white'
                : 'bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700'
            }`}
          >
            {p}
          </button>
        )
      )}

      <button
        onClick={() => onPageChange(page + 1)}
        disabled={page >= totalPages}
        className="px-3 py-1.5 rounded text-sm bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
      >
        &rarr;
      </button>
    </div>
  )
}
