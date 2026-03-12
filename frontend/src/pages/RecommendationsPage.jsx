// Page recommandations reçues : liste tous les médias recommandés à l'utilisateur
// par ses amis, avec un lien vers la page de détail du média concerné.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getRecommendations } from '../api/recommendations'
import { TypeBadge } from '../components/ui/Badge'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import EmptyState from '../components/ui/EmptyState'
import { useToast } from '../context/ToastContext'

export default function RecommendationsPage() {
  const { addToast } = useToast()
  const [recos, setRecos] = useState([])
  const [loading, setLoading] = useState(true)

  // addToast dans les dépendances : requis par exhaustive-deps, stable car fourni par Context
  useEffect(() => {
    getRecommendations()
      .then((res) => setRecos(res.data.recommendations))
      .catch(() => addToast('Erreur lors du chargement des recommandations', 'error'))
      .finally(() => setLoading(false))
  }, [addToast])

  if (loading) return <LoadingSpinner />

  return (
    <div>
      <div className="mb-4">
        <Link to="/friends" className="text-gray-400 hover:text-white text-sm">&larr; Retour aux amis</Link>
      </div>

      <h1 className="text-2xl font-bold mb-6">Recommandations reçues</h1>

      {recos.length === 0 && <EmptyState message="Aucune recommandation reçue." />}

      {recos.length > 0 && (
        <div className="space-y-3">
          {recos.map((r) => (
            <div key={r.id} className="bg-gray-800 rounded-lg p-4 border border-gray-700">
              <div className="flex items-start justify-between">
                <div>
                  {/* Lien vers la page TMDB si le média a un tmdb_id, sinon vers la page locale */}
                  <Link
                    to={r.media.tmdb_id ? `/tmdb/${r.media.tmdb_id}?type=${r.media.media_type === 'movie' ? 'movie' : 'tv'}` : `/catalogue/${r.media.id}`}
                    className="font-semibold hover:text-cyan-400 transition-colors"
                  >
                    {r.media.title}
                  </Link>
                  <div className="flex items-center gap-2 mt-1">
                    <TypeBadge type={r.media.media_type} label={r.media.type_label} />
                    <span className="text-gray-400 text-sm">
                      de {r.from_user.username}
                    </span>
                    {r.created_at && (
                      <span className="text-gray-500 text-sm">
                        {new Date(r.created_at).toLocaleDateString('fr-FR')}
                      </span>
                    )}
                  </div>
                </div>
              </div>
              {r.message && (
                <p className="text-gray-400 text-sm mt-2 italic">"{r.message}"</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
