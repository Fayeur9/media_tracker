// Page profil d'un ami : affiche le top global, les derniers médias terminés
// et l'historique des recommandations envoyées par l'utilisateur courant à cet ami.
// Contient également une modal pour envoyer une nouvelle recommandation via TMDB.
import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { getFriendProfile } from '../api/friends'
import { searchTmdb } from '../api/tmdb'
import { sendRecommendation } from '../api/recommendations'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import Modal from '../components/ui/Modal'

export default function FriendProfilePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { addToast } = useToast()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  // showReco contrôle l'affichage de la modal d'envoi de recommandation
  const [showReco, setShowReco] = useState(false)
  const [searchTitle, setSearchTitle] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [recoMessage, setRecoMessage] = useState('')
  const [recoSuccess, setRecoSuccess] = useState('')
  const [recoError, setRecoError] = useState('')

  // Charge le profil de l'ami ; redirige vers /friends si l'ID est invalide ou non-ami
  useEffect(() => {
    getFriendProfile(id)
      .then((res) => setData(res.data))
      .catch(() => {
        addToast('Profil introuvable', 'error')
        navigate('/friends')
      })
      .finally(() => setLoading(false))
  }, [id, navigate, addToast])

  async function handleSearch(e) {
    e.preventDefault()
    if (!searchTitle.trim()) return
    try {
      const res = await searchTmdb(searchTitle)
      setSearchResults(res.data.results)
    } catch {
      addToast('Erreur lors de la recherche', 'error')
    }
  }

  async function handleRecommend(tmdbId, mediaType) {
    setRecoError('')
    setRecoSuccess('')
    try {
      await sendRecommendation(parseInt(id), tmdbId, mediaType === 'movie' ? 'movie' : 'tv', recoMessage || null)
      setRecoSuccess('Recommandation envoyée !')
      setSearchResults([])
      setSearchTitle('')
      setRecoMessage('')
      // Recharge le profil pour mettre à jour la liste des recommandations envoyées
      const res = await getFriendProfile(id)
      setData(res.data)
    } catch (err) {
      setRecoError(err.response?.data?.error || 'Erreur')
    }
  }

  if (loading) return <LoadingSpinner />
  if (!data) return null

  const { friend, top_global, recent_completed, sent_recommendations } = data

  return (
    <div>
      <div className="mb-4">
        <Link to="/friends" className="text-gray-400 hover:text-white text-sm">&larr; Retour aux amis</Link>
      </div>

      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">{friend.username}</h1>
          <p className="text-gray-400 text-sm font-mono">{friend.friend_code}</p>
        </div>
        <button
          onClick={() => setShowReco(true)}
          className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors"
        >
          Recommander un média
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Top global de l'ami (lecture seule) */}
        <div className="bg-gray-800 rounded-lg p-4">
          <h2 className="text-lg font-semibold mb-3">Top Global</h2>
          {top_global.length === 0 ? (
            <p className="text-gray-500 text-sm">Aucun classement.</p>
          ) : (
            <div className="space-y-2">
              {top_global.map((e) => (
                <div key={e.id} className="flex items-center gap-3">
                  <span className="text-purple-400 font-bold w-8">#{e.global_rank}</span>
                  <span>{e.media.title}</span>
                  {e.rating && <span className="text-yellow-400 text-sm ml-auto">{parseFloat(e.rating).toFixed(1)}/10</span>}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Derniers médias terminés par l'ami */}
        <div className="bg-gray-800 rounded-lg p-4">
          <h2 className="text-lg font-semibold mb-3">Derniers terminés</h2>
          {recent_completed.length === 0 ? (
            <p className="text-gray-500 text-sm">Aucun média terminé.</p>
          ) : (
            <div className="space-y-2">
              {recent_completed.map((e) => (
                <div key={e.id} className="flex items-center justify-between">
                  <span>{e.media.title}</span>
                  {e.rating && <span className="text-yellow-400 text-sm">{parseFloat(e.rating).toFixed(1)}/10</span>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Section visible seulement si l'utilisateur a déjà envoyé des recommandations à cet ami */}
      {sent_recommendations.length > 0 && (
        <div className="bg-gray-800 rounded-lg p-4 mt-6">
          <h2 className="text-lg font-semibold mb-3">Vos recommandations envoyées</h2>
          <div className="space-y-2">
            {sent_recommendations.map((r) => (
              <div key={r.id} className="flex items-center justify-between text-sm">
                <span>{r.media.title}</span>
                {r.message && <span className="text-gray-500 italic">"{r.message}"</span>}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Modal d'envoi de recommandation : recherche TMDB + message optionnel */}
      <Modal open={showReco} onClose={() => { setShowReco(false); setRecoSuccess(''); setRecoError('') }} title={`Recommander à ${friend.username}`}>
        {recoSuccess && <p className="text-green-400 text-sm mb-3">{recoSuccess}</p>}
        {recoError && <p className="text-red-400 text-sm mb-3">{recoError}</p>}

        <form onSubmit={handleSearch} className="flex gap-2 mb-3">
          <input
            type="text"
            value={searchTitle}
            onChange={(e) => setSearchTitle(e.target.value)}
            placeholder="Rechercher sur TMDB..."
            className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
          />
          <button type="submit" className="bg-cyan-600 text-white px-3 py-2 rounded text-sm hover:bg-cyan-700">
            Chercher
          </button>
        </form>

        {/* Message optionnel saisi avant de cliquer sur un résultat */}
        <div className="mb-3">
          <input
            type="text"
            value={recoMessage}
            onChange={(e) => setRecoMessage(e.target.value)}
            placeholder="Message (optionnel)"
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
          />
        </div>

        {/* La liste défile si elle est longue pour ne pas sortir de l'écran */}
        {searchResults.length > 0 && (
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {searchResults.map((m) => (
              <button
                key={m.tmdb_id}
                onClick={() => handleRecommend(m.tmdb_id, m.media_type)}
                className="w-full text-left bg-gray-700 rounded p-3 hover:bg-gray-600 transition-colors"
              >
                <span className="font-medium">{m.title}</span>
                <span className="text-gray-400 text-sm ml-2">{m.type_label}</span>
                {m.year && <span className="text-gray-500 text-sm ml-2">({m.year})</span>}
              </button>
            ))}
          </div>
        )}
      </Modal>
    </div>
  )
}
