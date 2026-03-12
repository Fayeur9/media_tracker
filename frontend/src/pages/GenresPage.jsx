// Page genres : liste tous les genres disponibles dans l'application.
// Les utilisateurs admin voient en plus un formulaire d'ajout et un bouton de suppression.
// Les utilisateurs standards ont un accès lecture seule.
import { useEffect, useState, useCallback } from 'react'
import { getGenres, createGenre, deleteGenre } from '../api/genres'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import ConfirmDialog from '../components/ui/ConfirmDialog'

export default function GenresPage() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const [genres, setGenres] = useState([])
  const [loading, setLoading] = useState(true)
  const [newName, setNewName] = useState('')
  const [error, setError] = useState('')
  // toDelete stocke le genre en attente de confirmation avant suppression
  const [toDelete, setToDelete] = useState(null)

  // loadGenres mémorisé pour être appelé aussi bien au montage qu'après ajout/suppression
  const loadGenres = useCallback(() => {
    getGenres()
      .then((res) => setGenres(res.data.genres))
      .catch(() => addToast('Erreur lors du chargement des genres', 'error'))
      .finally(() => setLoading(false))
  }, [addToast])

  useEffect(() => { loadGenres() }, [loadGenres])

  async function handleAdd(e) {
    e.preventDefault()
    setError('')
    if (!newName.trim()) return
    try {
      await createGenre(newName.trim())
      setNewName('')
      loadGenres()
    } catch (err) {
      setError(err.response?.data?.error || 'Erreur')
    }
  }

  async function handleDelete() {
    if (!toDelete) return
    try {
      await deleteGenre(toDelete.id)
      setToDelete(null)
      loadGenres()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la suppression', 'error')
    }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Gestion des genres</h1>

      {/* Formulaire d'ajout visible uniquement pour les admins */}
      {user?.role === 'admin' && (
        <div className="bg-gray-800 rounded-lg p-4 mb-6 max-w-lg">
          <form onSubmit={handleAdd} className="flex gap-2">
            <input
              type="text"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Nouveau genre..."
              className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
            />
            <button
              type="submit"
              className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors"
            >
              Ajouter
            </button>
          </form>
          {error && <p className="text-red-400 text-sm mt-2">{error}</p>}
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
        {genres.map((g) => (
          <div key={g.id} className="bg-gray-800 rounded px-4 py-3 flex items-center justify-between">
            <span>{g.name}</span>
            {/* Bouton de suppression visible uniquement pour les admins */}
            {user?.role === 'admin' && (
              <button
                onClick={() => setToDelete(g)}
                className="text-red-400 hover:text-red-300 text-sm ml-2"
              >
                &times;
              </button>
            )}
          </div>
        ))}
      </div>

      <ConfirmDialog
        open={!!toDelete}
        onClose={() => setToDelete(null)}
        onConfirm={handleDelete}
        title="Supprimer le genre"
        message={`Supprimer le genre "${toDelete?.name}" ?`}
        confirmLabel="Supprimer"
        danger
      />
    </div>
  )
}
