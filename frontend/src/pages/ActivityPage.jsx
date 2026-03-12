// Page fil d'activité : affiche les événements récents soit des amis, soit de
// l'utilisateur lui-même, avec pagination côté serveur.
// Chaque type d'événement a une couleur distincte pour faciliter la lecture rapide.
import { useEffect, useState } from 'react'
import { getFriendsActivity, getMyActivity } from '../api/activity'
import { useToast } from '../context/ToastContext'
import { SkeletonActivityList } from '../components/ui/Skeleton'
import EmptyState from '../components/ui/EmptyState'
import Pagination from '../components/ui/Pagination'

// Palette de couleurs par type d'événement — cohérente entre la bordure gauche,
// le point indicateur et le label de l'événement
const EVENT_COLORS = {
  add_to_list: { border: 'border-l-amber-500', dot: 'bg-amber-500', label: 'text-amber-400' },
  status_change: { border: 'border-l-cyan-500', dot: 'bg-cyan-500', label: 'text-cyan-400' },
  rating: { border: 'border-l-yellow-400', dot: 'bg-yellow-400', label: 'text-yellow-400' },
  progress: { border: 'border-l-lime-500', dot: 'bg-lime-500', label: 'text-lime-400' },
  remove_from_list: { border: 'border-l-red-500', dot: 'bg-red-500', label: 'text-red-400' },
  recommendation: { border: 'border-l-purple-500', dot: 'bg-purple-500', label: 'text-purple-400' },
}

// Couleur neutre pour les types d'événements non répertoriés dans EVENT_COLORS
const DEFAULT_COLOR = { border: 'border-l-gray-600', dot: 'bg-gray-500', label: 'text-gray-400' }

export default function ActivityPage() {
  const { addToast } = useToast()
  // tab = 'friends' | 'me' — détermine quelle API appeler
  const [tab, setTab] = useState('friends')
  const [activities, setActivities] = useState([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)

  // Le fetcher change selon l'onglet actif — page et tab sont les deux axes de pagination
  useEffect(() => {
    setLoading(true)
    const fetcher = tab === 'friends' ? getFriendsActivity : getMyActivity
    fetcher(page, 10)
      .then((res) => {
        setActivities(res.data.activities)
        setTotalPages(res.data.pagination.total_pages)
      })
      .catch(() => addToast('Erreur lors du chargement de l\'activité', 'error'))
      .finally(() => setLoading(false))
  }, [tab, page, addToast])

  // Changement d'onglet : remet la pagination à 1 pour ne pas rester sur une page inexistante
  function handleTabChange(newTab) {
    setTab(newTab)
    setPage(1)
  }

  // Convertit un timestamp ISO en date relative lisible ("il y a 5min", "hier", etc.)
  function formatRelativeDate(isoStr) {
    if (!isoStr) return ''
    const diff = (Date.now() - new Date(isoStr).getTime()) / 1000
    if (diff < 3600) {
      const min = Math.floor(diff / 60)
      return min > 0 ? `il y a ${min}min` : "à l'instant"
    }
    if (diff < 86400) return `il y a ${Math.floor(diff / 3600)}h`
    if (diff < 172800) return 'hier'
    return `il y a ${Math.floor(diff / 86400)}j`
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Fil d&apos;activité</h1>

      {/* Sélecteur d'onglet : amis / mon historique */}
      <div className="flex bg-gray-800 rounded overflow-hidden mb-6 w-fit">
        <button
          onClick={() => handleTabChange('friends')}
          className={`px-4 py-2 text-sm transition-colors ${tab === 'friends' ? 'bg-cyan-600 text-white' : 'text-gray-400 hover:text-white'}`}
        >
          Mes amis
        </button>
        <button
          onClick={() => handleTabChange('me')}
          className={`px-4 py-2 text-sm transition-colors ${tab === 'me' ? 'bg-cyan-600 text-white' : 'text-gray-400 hover:text-white'}`}
        >
          Mon historique
        </button>
      </div>

      {loading && <SkeletonActivityList count={10} />}

      {!loading && activities.length === 0 && (
        <EmptyState message={tab === 'friends' ? "Aucune activité récente de vos amis." : "Aucune activité enregistrée."} />
      )}

      {!loading && activities.length > 0 && (
        <>
          <div className="mb-4">
            <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
          </div>
          <div className="space-y-3">
            {activities.map((a) => {
              // Fallback sur DEFAULT_COLOR si le type d'événement est inconnu
              const colors = EVENT_COLORS[a.event_type] || DEFAULT_COLOR
              return (
                <div key={a.id} className={`bg-gray-800 rounded-lg p-4 border-l-4 ${colors.border} flex items-center justify-between`}>
                  <div className="flex items-center gap-3">
                    {/* Avatar de l'utilisateur ou initiale de substitution */}
                    {a.user.avatar ? (
                      <img src={a.user.avatar} alt="" className="w-8 h-8 rounded-full object-cover flex-shrink-0" />
                    ) : (
                      <div className="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center text-xs text-gray-400 font-semibold flex-shrink-0">
                        {a.user.username[0]?.toUpperCase()}
                      </div>
                    )}
                    <div className="text-sm">
                      <span className="font-semibold text-white">{a.user.username}</span>
                      <span className="text-gray-500 mx-1.5">•</span>
                      <span className={colors.label}>{a.event_label}</span>
                      {a.media && (
                        <span className="text-white font-medium ml-1">{a.media.title}</span>
                      )}
                      {a.details && (
                        <span className="text-gray-400 ml-1">- {a.details}</span>
                      )}
                    </div>
                  </div>
                  <span className="text-gray-500 text-xs whitespace-nowrap ml-4">
                    {formatRelativeDate(a.created_at)}
                  </span>
                </div>
              )
            })}
          </div>
          <Pagination page={page} totalPages={totalPages} onPageChange={setPage} />
        </>
      )}
    </div>
  )
}
