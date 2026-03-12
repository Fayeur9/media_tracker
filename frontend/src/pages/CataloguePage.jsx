// Page catalogue : permet de rechercher des films, séries et animes via l'API TMDB,
// de les parcourir par page, et d'ajouter un média directement à sa watchlist.
// Le catalogue local n'est pas affiché ici — seul TMDB est interrogé.
import { useEffect, useState, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { searchTmdb } from '../api/tmdb'
import { getWatchlistTmdbIds, addToWatchlist } from '../api/watchlist'
import { useToast } from '../context/ToastContext'
import { TypeBadge } from '../components/ui/Badge'
import { SkeletonGrid } from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import Pagination from '../components/ui/Pagination'

export default function CataloguePage() {
  const { addToast } = useToast()
  const [title, setTitle] = useState('')
  const [type, setType] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  // searched permet de distinguer "pas encore cherché" (pas d'EmptyState) de "0 résultat"
  const [searched, setSearched] = useState(false)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  // Map tmdb_id -> true pour savoir quels médias sont déjà dans la watchlist sans refetch
  const [inWatchlist, setInWatchlist] = useState({})
  // addingId évite les double-clics : on désactive le bouton pendant la requête en cours
  const [addingId, setAddingId] = useState(null)

  // Pré-charge les tmdb_ids de la watchlist au montage pour marquer les médias déjà ajoutés
  useEffect(() => {
    getWatchlistTmdbIds().then((res) => {
      const map = {}
      for (const id of res.data.tmdb_ids) map[id] = true
      setInWatchlist(map)
    }).catch(() => {})
  }, [])

  // doSearch est mémorisé pour pouvoir être appelé depuis handleSearch et handlePageChange
  // sans recréer une nouvelle fonction à chaque rendu
  const doSearch = useCallback((query, searchType, p = 1) => {
    if (!query.trim()) return
    setLoading(true)
    setSearched(true)
    searchTmdb(query, searchType, p)
      .then((res) => {
        setResults(res.data.results)
        setTotalPages(res.data.total_pages)
        setPage(res.data.page)
      })
      .catch(() => addToast('Erreur lors de la recherche TMDB', 'error'))
      .finally(() => setLoading(false))
  }, [addToast])

  function handleSearch(e) {
    e.preventDefault()
    // Toujours revenir à la page 1 lors d'une nouvelle recherche
    doSearch(title, type, 1)
  }

  function handlePageChange(newPage) {
    doSearch(title, type, newPage)
  }

  async function handleAddToWatchlist(e, tmdbId, mediaType) {
    // Stoppe la propagation pour ne pas déclencher le Link parent (navigation vers le détail)
    e.preventDefault()
    e.stopPropagation()
    if (inWatchlist[tmdbId] || addingId === tmdbId) return
    setAddingId(tmdbId)
    try {
      await addToWatchlist(tmdbId, mediaType === 'movie' ? 'movie' : 'tv')
      setInWatchlist((prev) => ({ ...prev, [tmdbId]: true }))
      addToast('Ajouté à votre liste')
    } catch (err) {
      // 409 = déjà dans la liste (race condition ou ajout depuis un autre onglet)
      if (err.response?.status === 409) {
        setInWatchlist((prev) => ({ ...prev, [tmdbId]: true }))
      } else {
        addToast(err.response?.data?.error || 'Erreur', 'error')
      }
    } finally {
      setAddingId(null)
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Catalogue</h1>
      </div>

      <form onSubmit={handleSearch} className="bg-gray-800 rounded-lg p-4 mb-6">
        <div className="flex flex-wrap gap-3">
          <input
            type="text"
            placeholder="Rechercher un film, une série, un anime..."
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500 flex-1 min-w-[200px]"
          />
          <select
            value={type}
            onChange={(e) => setType(e.target.value)}
            className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
          >
            <option value="">Tous les types</option>
            <option value="movie">Film</option>
            <option value="tv">Série / Anime</option>
          </select>
          <button
            type="submit"
            className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors whitespace-nowrap"
          >
            Rechercher
          </button>
        </div>
      </form>

      {loading && <SkeletonGrid count={6} />}

      {/* État initial : aucune recherche effectuée */}
      {!loading && !searched && (
        <EmptyState message="Recherchez un titre pour explorer le catalogue TMDB." />
      )}

      {/* Recherche effectuée mais aucun résultat */}
      {!loading && searched && results.length === 0 && (
        <EmptyState message="Aucun résultat trouvé." />
      )}

      {!loading && results.length > 0 && (
        <>
          {/* Pagination en haut pour éviter de devoir scroller après le chargement */}
          <div className="mb-4">
            <Pagination page={page} totalPages={totalPages} onPageChange={handlePageChange} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {results.map((m) => (
              <Link
                key={m.tmdb_id}
                to={`/tmdb/${m.tmdb_id}?type=${m.media_type === 'movie' ? 'movie' : 'tv'}`}
                className="bg-gray-800 rounded-lg overflow-hidden hover:bg-gray-750 transition-colors border border-gray-700 hover:border-gray-600"
              >
                <div className="flex">
                  {m.poster_path ? (
                    <img
                      src={m.poster_path}
                      alt={m.title}
                      className="w-[88px] self-stretch object-cover flex-shrink-0"
                    />
                  ) : (
                    <div className="w-[88px] self-stretch bg-gray-700 flex items-center justify-center flex-shrink-0">
                      <span className="text-gray-500 text-xs">N/A</span>
                    </div>
                  )}
                  <div className="p-3 flex-1 min-w-0">
                    <div className="flex items-start justify-between mb-1">
                      <h3 className="font-semibold text-white text-sm truncate mr-2">{m.title}</h3>
                      <TypeBadge type={m.media_type} label={m.type_label} />
                    </div>
                    <div className="text-xs text-gray-400 mb-1">
                      {m.year || 'N/A'}
                    </div>
                    {/* On limite à 3 genres pour ne pas surcharger la carte */}
                    {m.genre_names?.length > 0 && (
                      <div className="flex flex-wrap gap-1 mb-1">
                        {m.genre_names.slice(0, 3).map((name) => (
                          <span key={name} className="text-xs bg-gray-700 text-gray-300 px-2 py-0.5 rounded">
                            {name}
                          </span>
                        ))}
                      </div>
                    )}
                    <div className="flex items-center justify-between mt-1">
                      {m.vote_average > 0 ? (
                        <span className="text-yellow-400 text-xs font-medium">{m.vote_average.toFixed(1)}/10</span>
                      ) : <span />}
                      {/* Le bouton doit stopper la propagation pour ne pas naviguer vers le détail */}
                      <button
                        onClick={(e) => handleAddToWatchlist(e, m.tmdb_id, m.media_type)}
                        disabled={!!inWatchlist[m.tmdb_id] || addingId === m.tmdb_id}
                        className={`text-xs px-2 py-1 rounded transition-colors ${
                          inWatchlist[m.tmdb_id]
                            ? 'bg-green-600/20 text-green-400 cursor-default'
                            : addingId === m.tmdb_id
                              ? 'bg-gray-600 text-gray-400 cursor-wait'
                              : 'bg-cyan-600/20 text-cyan-400 hover:bg-cyan-600/40'
                        }`}
                      >
                        {inWatchlist[m.tmdb_id] ? 'Dans ma liste' : addingId === m.tmdb_id ? '...' : '+ Ma liste'}
                      </button>
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
          <Pagination page={page} totalPages={totalPages} onPageChange={handlePageChange} />
        </>
      )}
    </div>
  )
}
