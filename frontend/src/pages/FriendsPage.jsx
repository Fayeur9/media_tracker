// Page amis : liste les amis de l'utilisateur, permet d'en ajouter via un code ami
// et d'en supprimer après confirmation. Les amitiés sont bidirectionnelles côté API.
import { useEffect, useState, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { getFriends, addFriend, removeFriend } from '../api/friends'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import EmptyState from '../components/ui/EmptyState'
import ConfirmDialog from '../components/ui/ConfirmDialog'

export default function FriendsPage() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const [friends, setFriends] = useState([])
  const [loading, setLoading] = useState(true)
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  // toRemove stocke l'ami à supprimer en attendant la confirmation dans le dialogue
  const [toRemove, setToRemove] = useState(null)

  // load mémorisé pour être stable en référence et pouvoir être rappelé après ajout/suppression
  const load = useCallback(() => {
    getFriends()
      .then((res) => setFriends(res.data.friends))
      .catch(() => addToast('Erreur lors du chargement des amis', 'error'))
      .finally(() => setLoading(false))
  }, [addToast])

  useEffect(() => { load() }, [load])

  async function handleAdd(e) {
    e.preventDefault()
    setError('')
    setSuccess('')
    if (!code.trim()) return
    try {
      const res = await addFriend(code.trim())
      setSuccess(`${res.data.friend.username} ajouté(e) !`)
      setCode('')
      load()
    } catch (err) {
      setError(err.response?.data?.error || 'Erreur')
    }
  }

  async function handleRemove() {
    if (!toRemove) return
    try {
      await removeFriend(toRemove.id)
      setToRemove(null)
      load()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la suppression', 'error')
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Amis</h1>

      {/* Affichage du code ami de l'utilisateur + formulaire d'ajout */}
      <div className="bg-gray-800 rounded-lg p-4 mb-6">
        <div className="flex items-center gap-4 mb-4">
          <span className="text-gray-400 text-sm">Mon code ami :</span>
          <span className="bg-gray-700 px-3 py-1 rounded font-mono text-green-400 font-bold">
            {user?.friend_code}
          </span>
        </div>

        {/* Le code est converti en majuscules à la saisie pour correspondre au format de l'API */}
        <form onSubmit={handleAdd} className="flex gap-2">
          <input
            type="text"
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            placeholder="Code ami (ex: XXXX-XXXX)"
            className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm font-mono focus:outline-none focus:border-cyan-500"
          />
          <button
            type="submit"
            className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors"
          >
            Ajouter
          </button>
        </form>
        {error && <p className="text-red-400 text-sm mt-2">{error}</p>}
        {success && <p className="text-green-400 text-sm mt-2">{success}</p>}
      </div>

      {/* Raccourci vers la page des recommandations reçues */}
      <div className="flex items-center gap-2 mb-4">
        <Link
          to="/recommendations"
          className="bg-gray-700 text-gray-300 px-4 py-2 rounded text-sm hover:bg-gray-600 transition-colors"
        >
          Recommandations reçues
        </Link>
      </div>

      {loading && <LoadingSpinner />}

      {!loading && friends.length === 0 && (
        <EmptyState message="Vous n'avez pas encore d'amis. Partagez votre code !" />
      )}

      {!loading && friends.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {friends.map((f) => (
            <div key={f.id} className="bg-gray-800 rounded-lg p-4 border border-gray-700 flex items-center justify-between">
              {/* Clic sur la carte mène au profil public de l'ami */}
              <Link
                to={`/friends/${f.id}`}
                className="flex items-center gap-3 hover:text-cyan-400 transition-colors"
              >
                {f.avatar ? (
                  <img src={f.avatar} alt="" className="w-10 h-10 rounded-full object-cover flex-shrink-0" />
                ) : (
                  // Initiale comme avatar de substitution
                  <div className="w-10 h-10 rounded-full bg-gray-700 flex items-center justify-center text-sm text-gray-400 font-semibold flex-shrink-0">
                    {f.username[0]?.toUpperCase()}
                  </div>
                )}
                <div>
                  <div className="font-semibold">{f.username}</div>
                  <div className="text-gray-500 text-sm font-mono">{f.friend_code}</div>
                </div>
              </Link>
              <button
                onClick={() => setToRemove(f)}
                className="text-red-400 hover:text-red-300 text-sm"
              >
                Supprimer
              </button>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={!!toRemove}
        onClose={() => setToRemove(null)}
        onConfirm={handleRemove}
        title="Supprimer un ami"
        message={`Retirer ${toRemove?.username} de vos amis ?`}
        confirmLabel="Supprimer"
        danger
      />
    </div>
  )
}
