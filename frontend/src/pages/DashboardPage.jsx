// Tableau de bord : vue d'ensemble personnalisée avec statistiques de la watchlist
// de l'utilisateur connecté (compteurs, notes moyennes, distribution par statut,
// moyennes par genre) et les 5 dernières activités.
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getStats } from '../api/stats'
import { getMyActivity } from '../api/activity'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'

export default function DashboardPage() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const [stats, setStats] = useState(null)
  const [activities, setActivities] = useState([])
  const [loading, setLoading] = useState(true)

  // Charge les stats et les 5 dernières activités en parallèle pour limiter le nombre de requêtes
  useEffect(() => {
    Promise.all([getStats(), getMyActivity(1, 5)])
      .then(([sRes, aRes]) => {
        setStats(sRes.data.stats)
        setActivities(aRes.data.activities)
      })
      .catch(() => addToast('Erreur lors du chargement du tableau de bord', 'error'))
      .finally(() => setLoading(false))
  }, [addToast])

  if (loading) return <LoadingSpinner />

  // Calcul du total toutes catégories pour la StatCard "Total"
  const total = (stats?.total_movies || 0) + (stats?.total_series || 0) + (stats?.total_animes || 0)
  const statusDist = stats?.status_distribution || {}
  // maxCount sert à normaliser les barres de progression (évite une division par zéro)
  const maxCount = Math.max(...Object.values(statusDist), 1)

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">
        Bienvenue, <span className="text-cyan-400">{user?.username}</span>
      </h1>

      {/* Compteurs */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        <StatCard label="Total" value={total} color="cyan" />
        <StatCard label="Films" value={stats?.total_movies} color="purple" />
        <StatCard label="Séries" value={stats?.total_series} color="cyan" />
        <StatCard label="Animes" value={stats?.total_animes} color="yellow" />
        <StatCard label="Épisodes" value={stats?.total_episodes} color="green" />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        {/* Notes moyennes */}
        <div className="bg-gray-800 rounded-lg p-4">
          <h2 className="text-lg font-semibold mb-4">Notes moyennes</h2>
          <div className="space-y-3">
            <AvgRow label="Globale" value={stats?.avg_rating} />
            <AvgRow label="Films" value={stats?.avg_rating_movie} />
            <AvgRow label="Séries" value={stats?.avg_rating_series} />
            <AvgRow label="Animes" value={stats?.avg_rating_anime} />
          </div>
        </div>

        {/* Distribution par statut — barres proportionnelles à maxCount */}
        <div className="bg-gray-800 rounded-lg p-4">
          <h2 className="text-lg font-semibold mb-4">Distribution par statut</h2>
          <div className="space-y-2">
            {Object.entries(statusDist).sort().map(([label, count]) => (
              <div key={label}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="text-gray-400">{label}</span>
                  <span className="font-medium">{count}</span>
                </div>
                <div className="bg-gray-700 rounded-full h-2">
                  <div
                    className="bg-cyan-500 rounded-full h-2 transition-all"
                    style={{ width: `${(count / maxCount) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Moyennes par genre — section conditionnelle : masquée si aucun genre noté */}
        {stats?.avg_by_genre && Object.keys(stats.avg_by_genre).length > 0 && (
          <div className="bg-gray-800 rounded-lg p-4 md:col-span-2">
            <h2 className="text-lg font-semibold mb-4">Moyennes par genre</h2>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {Object.entries(stats.avg_by_genre).sort().map(([genre, avg]) => (
                <div key={genre} className="flex justify-between bg-gray-700 rounded px-3 py-2">
                  <span className="text-gray-300 text-sm">{genre}</span>
                  <span className="text-yellow-400 font-medium text-sm">{avg}/10</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Activité récente — limité à 5 entrées, lien vers la page complète */}
        <div className="bg-gray-800 rounded-lg p-4 md:col-span-2">
          <h2 className="text-lg font-semibold mb-3">Activité récente</h2>
          {activities.length === 0 ? (
            <p className="text-gray-500 text-sm">Aucune activité récente.</p>
          ) : (
            <div className="space-y-2">
              {activities.map((a) => (
                <div key={a.id} className="text-sm">
                  <span className="text-gray-400">{a.event_label}</span>
                  {a.media && (
                    <span className="text-cyan-400 ml-1">{a.media.title}</span>
                  )}
                  {a.details && (
                    <span className="text-gray-500 ml-1">- {a.details}</span>
                  )}
                </div>
              ))}
            </div>
          )}
          <div className="mt-4">
            <Link to="/activity" className="text-cyan-400 text-sm hover:underline">
              Voir tout
            </Link>
          </div>
        </div>
      </div>

    </div>
  )
}

// Carte affichant un compteur coloré avec son libellé
function StatCard({ label, value, color }) {
  const colorClasses = {
    cyan: 'text-cyan-400',
    purple: 'text-purple-400',
    yellow: 'text-yellow-400',
    green: 'text-green-400',
  }
  return (
    <div className="bg-gray-800 rounded-lg p-4 text-center">
      <div className={`text-2xl font-bold ${colorClasses[color] || 'text-white'}`}>{value ?? 0}</div>
      <div className="text-sm text-gray-400 mt-1">{label}</div>
    </div>
  )
}

// Ligne affichant une note moyenne — affiche "N/A" si aucune note enregistrée
function AvgRow({ label, value }) {
  return (
    <div className="flex justify-between">
      <span className="text-gray-400">{label}</span>
      <span className="font-medium text-yellow-400">{value ? `${value}/10` : 'N/A'}</span>
    </div>
  )
}
