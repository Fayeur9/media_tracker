// Page tops : permet à l'utilisateur de gérer ses classements personnels.
// Deux modes : top global (15 médias toutes catégories) et top par type (10 par catégorie).
// Le réordonnancement se fait en tapant un numéro et en pressant Entrée.
import { useEffect, useState, useCallback } from 'react'
import { getGlobalTop, getTypeTop, setGlobalRank, removeGlobalRank, setTypeRank, removeTypeRank, getUnrankedGlobal, getUnrankedType } from '../api/tops'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import EmptyState from '../components/ui/EmptyState'
import Modal from '../components/ui/Modal'
import ConfirmDialog from '../components/ui/ConfirmDialog'

export default function TopsPage() {
  const { addToast } = useToast()
  // tab = 'global' | 'type' — détermine quelle API appeler
  const [tab, setTab] = useState('global')
  const [mediaType, setMediaType] = useState('movie')
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [showAdd, setShowAdd] = useState(false)
  // unranked = médias éligibles à l'ajout (déjà dans la watchlist mais pas encore classés)
  const [unranked, setUnranked] = useState([])
  const [position, setPosition] = useState('')
  const [toRemove, setToRemove] = useState(null)

  // load mémorisé : se redéclenche automatiquement quand tab ou mediaType change
  const load = useCallback(() => {
    setLoading(true)
    const promise = tab === 'global' ? getGlobalTop() : getTypeTop(mediaType)
    promise
      .then((res) => setEntries(res.data.entries))
      .catch(() => addToast('Erreur lors du chargement du classement', 'error'))
      .finally(() => setLoading(false))
  }, [tab, mediaType])

  useEffect(() => { load() }, [load])

  // Charge la liste des médias non encore classés avant d'ouvrir la modal d'ajout
  async function openAddModal() {
    try {
      const res = tab === 'global' ? await getUnrankedGlobal() : await getUnrankedType(mediaType)
      setUnranked(res.data.entries)
      setShowAdd(true)
    } catch {
      addToast('Erreur lors du chargement des médias', 'error')
    }
  }

  async function handleAdd(entryId) {
    const pos = parseInt(position)
    // La position doit être saisie avant de cliquer sur un média
    if (!pos) return
    try {
      if (tab === 'global') {
        await setGlobalRank(entryId, pos)
      } else {
        await setTypeRank(entryId, pos)
      }
      setShowAdd(false)
      setPosition('')
      load()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de l\'ajout au classement', 'error')
    }
  }

  async function handleRemove() {
    if (!toRemove) return
    const entryId = toRemove.id
    setToRemove(null)
    try {
      if (tab === 'global') {
        await removeGlobalRank(entryId)
      } else {
        await removeTypeRank(entryId)
      }
      load()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors du retrait', 'error')
    }
  }

  // Réordonnancement déclenché par la touche Entrée dans le champ numérique de la carte
  async function handleReorder(entryId, newPos) {
    try {
      if (tab === 'global') {
        await setGlobalRank(entryId, newPos)
      } else {
        await setTypeRank(entryId, newPos)
      }
      load()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors du déplacement', 'error')
    }
  }

  // Limite maximale selon le mode : 15 pour le global, 10 par type
  const maxRank = tab === 'global' ? 15 : 10

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Mes Tops</h1>

      <div className="flex items-center gap-4 mb-6">
        {/* Sélecteur de mode (global / par type) */}
        <div className="flex bg-gray-800 rounded overflow-hidden">
          <button
            onClick={() => setTab('global')}
            className={`px-4 py-2 text-sm transition-colors ${tab === 'global' ? 'bg-cyan-600 text-white' : 'text-gray-400 hover:text-white'}`}
          >
            Global (15)
          </button>
          <button
            onClick={() => setTab('type')}
            className={`px-4 py-2 text-sm transition-colors ${tab === 'type' ? 'bg-cyan-600 text-white' : 'text-gray-400 hover:text-white'}`}
          >
            Par type (10)
          </button>
        </div>

        {/* Sélecteur de type visible uniquement en mode "par type" */}
        {tab === 'type' && (
          <select
            value={mediaType}
            onChange={(e) => setMediaType(e.target.value)}
            className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
          >
            <option value="movie">Films</option>
            <option value="series">Séries</option>
            <option value="anime">Animes</option>
          </select>
        )}

        <button
          onClick={openAddModal}
          className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors ml-auto"
        >
          Ajouter au top
        </button>
      </div>

      {loading && <LoadingSpinner />}

      {!loading && entries.length === 0 && (
        <EmptyState message="Votre top est vide." />
      )}

      {!loading && entries.length > 0 && (
        <div className="space-y-2">
          {entries.map((e) => {
            const rank = tab === 'global' ? e.global_rank : e.type_rank
            return (
              <div key={e.id} className="bg-gray-800 rounded-lg p-3 flex items-center gap-4 border border-gray-700">
                <div className="text-2xl font-bold text-purple-400 w-10 text-center">
                  #{rank}
                </div>
                <div className="flex-1">
                  <span className="font-medium">{e.media.title}</span>
                  <span className="text-gray-400 text-sm ml-2">{e.media.type_label}</span>
                  {e.rating && (
                    <span className="text-yellow-400 text-sm ml-2">{e.rating}/10</span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {/* Champ de réordonnancement : appuyer sur Entrée envoie la nouvelle position */}
                  <input
                    key={rank}
                    type="number"
                    min="1"
                    max={maxRank}
                    defaultValue={rank}
                    onKeyDown={(ev) => {
                      if (ev.key === 'Enter') {
                        const v = parseInt(ev.target.value)
                        if (v >= 1 && v <= maxRank) handleReorder(e.id, v)
                      }
                    }}
                    className="w-14 bg-gray-700 border border-gray-600 rounded px-2 py-1 text-white text-sm text-center focus:outline-none focus:border-cyan-500"
                  />
                  <button
                    onClick={() => setToRemove(e)}
                    className="text-red-400 hover:text-red-300 text-sm"
                  >
                    Retirer
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      <ConfirmDialog
        open={!!toRemove}
        onClose={() => setToRemove(null)}
        onConfirm={handleRemove}
        title="Retirer du top"
        message={`Retirer ${toRemove?.media?.title} de votre top ?`}
        confirmLabel="Retirer"
        danger
      />

      {/* Modal d'ajout : l'utilisateur saisit d'abord la position cible, puis clique sur le média */}
      <Modal open={showAdd} onClose={() => setShowAdd(false)} title="Ajouter au top">
        <div className="mb-4">
          <label className="text-sm text-gray-400 block mb-1">Position (1-{maxRank})</label>
          <input
            type="number"
            min="1"
            max={maxRank}
            value={position}
            onChange={(e) => setPosition(e.target.value)}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
          />
        </div>
        {unranked.length === 0 ? (
          <p className="text-gray-500 text-sm">Aucun média disponible à ajouter.</p>
        ) : (
          // Liste défilante pour ne pas bloquer l'affichage avec de nombreux médias
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {unranked.map((e) => (
              <button
                key={e.id}
                onClick={() => handleAdd(e.id)}
                // Désactivé tant que la position n'est pas renseignée
                disabled={!position}
                className="w-full text-left bg-gray-700 rounded p-3 hover:bg-gray-600 transition-colors disabled:opacity-50"
              >
                <span className="font-medium">{e.media.title}</span>
                <span className="text-gray-400 text-sm ml-2">{e.media.type_label}</span>
                {e.rating && <span className="text-yellow-400 text-sm ml-2">{e.rating}/10</span>}
              </button>
            ))}
          </div>
        )}
      </Modal>
    </div>
  )
}
