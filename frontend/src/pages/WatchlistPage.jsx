// Page watchlist : affiche la liste personnelle de l'utilisateur avec filtres,
// tri, recherche avec debounce, pagination côté serveur, et actions en ligne
// (changement de statut, notation, progression, suppression).
import { useEffect, useState, useCallback, useRef } from 'react'
import { getWatchlist, updateStatus, updateRating, updateProgress, removeFromWatchlist } from '../api/watchlist'
import WatchlistCard from '../components/WatchlistCard'
import { SkeletonGrid } from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import ConfirmDialog from '../components/ui/ConfirmDialog'
import Pagination from '../components/ui/Pagination'
import { useToast } from '../context/ToastContext'
import { STATUS_CHOICES } from '../constants'

// Options de tri disponibles — la clé correspond aux valeurs attendues par l'API
const SORT_OPTIONS = [
  { key: 'title', label: 'Titre A-Z' },
  { key: 'title_desc', label: 'Titre Z-A' },
  { key: 'rating', label: 'Note ↓' },
  { key: 'rating_asc', label: 'Note ↑' },
  { key: 'progress', label: 'Progression ↓' },
  { key: 'recent', label: 'Récent' },
  { key: 'year', label: 'Année ↓' },
]

export default function WatchlistPage() {
  const { addToast } = useToast()
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  // search = valeur brute du champ, debouncedSearch = valeur envoyée à l'API après délai
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [sort, setSort] = useState('title')
  const [toRemove, setToRemove] = useState(null)
  const searchTimer = useRef(null)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)

  // load est mémorisé : ses dépendances incluent tous les filtres actifs.
  // Quand un filtre change, une nouvelle fonction load est créée et useEffect la rappelle.
  const load = useCallback((p = 1) => {
    setLoading(true)
    const params = { page: p, per_page: 8, sort }
    if (statusFilter) params.status = statusFilter
    if (typeFilter) params.type = typeFilter
    if (debouncedSearch) params.search = debouncedSearch
    getWatchlist(params)
      .then((res) => {
        setEntries(res.data.entries)
        setTotalPages(res.data.pagination.total_pages)
        setTotal(res.data.pagination.total)
        setPage(res.data.pagination.page)
      })
      .catch(() => addToast('Erreur lors du chargement de la liste', 'error'))
      .finally(() => setLoading(false))
  }, [statusFilter, typeFilter, sort, debouncedSearch])

  useEffect(() => { load(page) }, [load, page])

  // Retourne un handler qui remet la pagination à 1 lors de tout changement de filtre
  function handleFilterChange(setter) {
    return (e) => {
      setter(e.target.value)
      setPage(1)
    }
  }

  // Debounce de 400ms sur la recherche : attend la fin de la frappe avant d'appeler l'API
  function handleSearchChange(e) {
    const val = e.target.value
    setSearch(val)
    clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => {
      setDebouncedSearch(val.trim())
      setPage(1)
    }, 400)
  }

  async function handleStatusChange(entry, newStatus) {
    try {
      await updateStatus(entry.id, newStatus)
      load(page)
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors du changement de statut', 'error')
    }
  }

  async function handleRating(entry, rating) {
    try {
      await updateRating(entry.id, rating)
      load(page)
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la notation', 'error')
    }
  }

  async function handleProgress(entry, progress) {
    try {
      await updateProgress(entry.id, progress)
      load(page)
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la mise à jour', 'error')
    }
  }

  async function handleRemove() {
    if (!toRemove) return
    try {
      await removeFromWatchlist(toRemove.id)
      setToRemove(null)
      load(page)
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la suppression', 'error')
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Ma liste</h1>

      <div className="flex flex-wrap gap-3 mb-6">
        <input
          type="text"
          placeholder="Rechercher un titre..."
          value={search}
          onChange={handleSearchChange}
          className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500 min-w-[180px]"
        />
        <select
          value={statusFilter}
          onChange={handleFilterChange(setStatusFilter)}
          className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
        >
          <option value="">Tous les statuts</option>
          {STATUS_CHOICES.map((s) => (
            <option key={s.value} value={s.value}>{s.label}</option>
          ))}
        </select>
        <select
          value={typeFilter}
          onChange={handleFilterChange(setTypeFilter)}
          className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
        >
          <option value="">Tous les types</option>
          <option value="movie">Film</option>
          <option value="series">Série</option>
          <option value="anime">Anime</option>
        </select>
        <select
          value={sort}
          onChange={handleFilterChange(setSort)}
          className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
        >
          {SORT_OPTIONS.map((s) => (
            <option key={s.key} value={s.key}>{s.label}</option>
          ))}
        </select>
      </div>

      {loading && <SkeletonGrid count={8} type="watchlist" />}

      {!loading && entries.length === 0 && (
        <EmptyState message="Aucune entrée dans votre liste." />
      )}

      {!loading && entries.length > 0 && (
        <>
          <p className="text-sm text-gray-400 mb-4">{total} entrée(s)</p>
          <div className="mb-4">
            <Pagination page={page} totalPages={totalPages} onPageChange={(p) => load(p)} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {entries.map((entry) => (
              <WatchlistCard
                key={entry.id}
                entry={entry}
                onStatusChange={handleStatusChange}
                onRating={handleRating}
                onProgress={handleProgress}
                onRemove={setToRemove}
                onReload={load}
              />
            ))}
          </div>
          <Pagination page={page} totalPages={totalPages} onPageChange={(p) => load(p)} />
        </>
      )}

      {/* Dialogue de confirmation avant suppression définitive d'une entrée */}
      <ConfirmDialog
        open={!!toRemove}
        onClose={() => setToRemove(null)}
        onConfirm={handleRemove}
        title="Retirer de la liste"
        message={`Retirer "${toRemove?.media?.title}" de votre liste ?`}
        confirmLabel="Retirer"
        danger
      />
    </div>
  )
}
