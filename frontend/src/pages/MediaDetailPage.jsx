// Page de détail d'un média : fonctionne dans deux modes distincts selon l'URL.
// - Mode TMDB (/tmdb/:tmdbId) : données fraîches depuis l'API TMDB, casting inclus.
// - Mode local (/catalogue/:id)  : données depuis la base locale, casting TMDB optionnel.
// L'ajout à la watchlist utilise une API différente selon le mode actif.
import { useEffect, useState } from 'react'
import { useParams, useSearchParams, Link, useNavigate } from 'react-router-dom'
import { getMedia } from '../api/media'
import { getTmdbDetails, getTmdbCredits } from '../api/tmdb'
import { addToWatchlist, addToWatchlistById } from '../api/watchlist'
import { TypeBadge } from '../components/ui/Badge'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import SeasonManager from '../components/SeasonManager'

export default function MediaDetailPage() {
  // id = identifiant local, tmdbId = identifiant TMDB (selon la route correspondante)
  const { id, tmdbId } = useParams()
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  // Valeur primitive extraite pour éviter les re-renders infinis dans useEffect
  const tmdbType = searchParams.get('type') || 'movie'

  const { addToast } = useToast()
  // isTmdbMode détermine quelle API appeler et comment interpréter les données reçues
  const isTmdbMode = !!tmdbId

  const [media, setMedia] = useState(null)
  const [cast, setCast] = useState([])
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')
  const [adding, setAdding] = useState(false)

  // Recharge les données chaque fois que l'identifiant change (navigation entre médias)
  useEffect(() => {
    setLoading(true)
    setCast([])
    setMedia(null)
    setMessage('')

    if (isTmdbMode) {
      getTmdbDetails(tmdbId, tmdbType)
        .then((res) => {
          setMedia(res.data.details)
          // Chaîne les deux appels : les crédits nécessitent que le détail soit chargé en premier
          return getTmdbCredits(tmdbId, tmdbType)
        })
        .then((cRes) => setCast(cRes.data.cast || []))
        .catch(() => addToast('Erreur lors du chargement des détails TMDB', 'error'))
        .finally(() => setLoading(false))
    } else {
      getMedia(id)
        .then((res) => {
          const m = res.data.media
          setMedia(m)
          // Charge le casting TMDB en parallèle si le média local a un tmdb_id lié
          if (m.tmdb_id) {
            const tmdbType = m.media_type === 'movie' ? 'movie' : 'tv'
            getTmdbCredits(m.tmdb_id, tmdbType)
              .then((cRes) => setCast(cRes.data.cast || []))
              .catch(() => {})
          }
        })
        // Si le média local n'existe pas, on redirige plutôt que d'afficher une erreur blanche
        .catch(() => navigate('/catalogue'))
        .finally(() => setLoading(false))
    }

  }, [id, tmdbId, isTmdbMode, tmdbType, navigate, addToast])

  async function handleAddToList() {
    if (adding) return
    setAdding(true)
    try {
      if (isTmdbMode) {
        // En mode TMDB, on passe l'ID et le type pour que le backend crée/récupère le média local
        await addToWatchlist(media.tmdb_id, tmdbType)
      } else {
        // En mode local, le média existe déjà : on l'ajoute directement par son ID interne
        await addToWatchlistById(media.id)
      }
      setMessage('Ajouté à votre liste !')
    } catch (err) {
      setMessage(err.response?.data?.error || 'Erreur')
    } finally {
      setAdding(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (!media) return <p className="text-gray-400 text-center py-8">Impossible de charger les détails.</p>

  // Normalisation des genres : format objet [{id, name}] en local, tableau de strings en mode TMDB
  const genres = isTmdbMode
    ? (media.genre_names || []).map((name) => ({ id: name, name }))
    : (media.genres || [])

  return (
    <div>
      <div className="mb-4">
        <Link to="/catalogue" className="text-gray-400 hover:text-white text-sm">&larr; Retour au catalogue</Link>
      </div>

      <div className="bg-gray-800 rounded-lg p-6">
        {/* En-tête : titre + actions */}
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold mb-2">{media.title}</h1>
            <div className="flex items-center gap-3">
              <TypeBadge type={media.media_type} label={media.type_label} />
              <span className="text-gray-400">{media.year || 'N/A'}</span>
              {media.episodes > 1 && (
                <span className="text-gray-400">{media.episodes} épisodes</span>
              )}
              {/* Note locale (calculée sur les ratings de la watchlist) vs note TMDB */}
              {!isTmdbMode && media.average_rating && (
                <span className="text-yellow-400 font-bold">{media.average_rating}/10</span>
              )}
              {isTmdbMode && media.vote_average > 0 && (
                <span className="text-yellow-400 font-bold">{media.vote_average.toFixed(1)}/10</span>
              )}
            </div>
            {media.director && (
              <div className="text-sm text-gray-400 mt-1">
                {media.media_type === 'movie' ? 'Réalisé par' : 'Créé par'}{' '}
                <span className="text-gray-200">{media.director}</span>
              </div>
            )}
          </div>
          <div className="flex gap-2 flex-shrink-0">
            <button
              onClick={handleAddToList}
              disabled={adding}
              className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors disabled:opacity-50"
            >
              {adding ? 'Ajout...' : 'Ajouter à ma liste'}
            </button>
          </div>
        </div>

        {message && (
          <div className="bg-cyan-500/20 text-cyan-400 p-3 rounded mb-6 text-sm">{message}</div>
        )}

        {/* Corps : poster à gauche, infos à droite */}
        <div className="flex gap-8">
          {media.poster_path && (
            <div className="w-64 flex-shrink-0">
              <div className="aspect-[10/16] rounded-lg overflow-hidden">
                <img
                  src={media.poster_path}
                  alt={media.title}
                  className="w-full h-full object-cover"
                />
              </div>
            </div>
          )}

          <div className="flex-1 min-w-0">
            {genres.length > 0 && (
              <div className="flex flex-wrap gap-2 mb-4">
                {genres.map((g) => (
                  <span key={g.id} className="bg-gray-700 text-gray-300 px-3 py-1 rounded text-sm">
                    {g.name}
                  </span>
                ))}
              </div>
            )}

            {media.synopsis && (
              <div className="mb-6">
                <h2 className="text-sm font-semibold text-gray-400 mb-1">Synopsis</h2>
                <p className="text-gray-300 leading-relaxed">{media.synopsis}</p>
              </div>
            )}

            {/* Carrousel de membres du casting — défilement horizontal */}
            {cast.length > 0 && (
              <div className="mb-6">
                <h2 className="text-sm font-semibold text-gray-400 mb-2">Casting</h2>
                <div className="flex gap-3 overflow-x-auto pb-2">
                  {cast.map((actor, i) => (
                    // Fallback sur l'index si l'acteur n'a pas d'ID stable
                    <div key={actor.id || actor.credit_id || i} className="flex-shrink-0 w-28 bg-gray-700/50 rounded-lg overflow-hidden">
                      {actor.profile_path ? (
                        <img
                          src={actor.profile_path}
                          alt={actor.name}
                          className="w-28 h-36 object-cover"
                        />
                      ) : (
                        <div className="w-28 h-36 bg-gray-600 flex items-center justify-center">
                          <span className="text-gray-400 text-2xl">?</span>
                        </div>
                      )}
                      <div className="p-2">
                        <div className="text-xs font-semibold text-white truncate">{actor.name}</div>
                        {actor.character && (
                          <div className="text-xs text-gray-400 truncate">{actor.character}</div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Saisons TMDB (lecture seule) — disponibles uniquement en mode TMDB */}
            {isTmdbMode && media.seasons?.length > 0 && (
              <div>
                <h2 className="text-sm font-semibold text-gray-400 mb-2">Saisons ({media.seasons.length})</h2>
                <div className="space-y-1">
                  {media.seasons.map((s) => (
                    <div key={s.season_number} className="flex justify-between bg-gray-700/50 rounded px-3 py-2 text-sm">
                      <span className="text-gray-300">S{s.season_number} - {s.title}</span>
                      <span className="text-gray-400">{s.episode_count} ep.</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* SeasonManager pour les médias locaux non-films : permet de gérer la progression par saison */}
            {!isTmdbMode && media.media_type !== 'movie' && (
              <SeasonManager mediaId={media.id} mediaType={media.media_type} />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
