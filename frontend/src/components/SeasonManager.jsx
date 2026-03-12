// SeasonManager.jsx — Affiche la liste des saisons d'un média (séries/anime).
// Ce composant est en lecture seule : il montre le découpage en saisons récupéré
// depuis l'API, sans permettre de modification. Pour les films, il ne rend rien.

import { useEffect, useState } from 'react'
import { getMediaSeasons } from '../api/seasons'
import { useToast } from '../context/ToastContext'

export default function SeasonManager({ mediaId, mediaType }) {
  const { addToast } = useToast()
  const [seasons, setSeasons] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Les films n'ont pas de saisons — on court-circuite le chargement
    if (mediaType === 'movie') return;
    setLoading(true)
    getMediaSeasons(mediaId)
      .then((res) => setSeasons(res.data.seasons))
      .catch(() => addToast('Erreur lors du chargement des saisons', 'error'))
      .finally(() => setLoading(false))
  }, [mediaId, mediaType, addToast])

  // Pas de rendu du tout pour les films
  if (mediaType === 'movie') return null

  return (
    <div className="mt-6">
      <h3 className="text-lg font-semibold text-white mb-3">Saisons</h3>

      {loading && <p className="text-gray-500 text-sm">Chargement...</p>}

      {!loading && seasons.length === 0 && (
        <p className="text-gray-500 text-sm">Aucune saison définie.</p>
      )}

      {!loading && seasons.length > 0 && (
        <div className="space-y-2">
          {seasons.map((s) => (
            <div key={s.id} className="flex items-center justify-between bg-gray-700 rounded px-3 py-2">
              <div className="text-sm">
                <span className="text-white font-medium">S{s.season_number}</span>
                {s.title && <span className="text-gray-300 ml-2">{s.title}</span>}
                <span className="text-gray-400 ml-2">({s.episode_count} ep.)</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
