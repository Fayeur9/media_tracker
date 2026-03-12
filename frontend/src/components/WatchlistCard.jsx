// WatchlistCard.jsx — Carte d'une entrée de watchlist.
// Gère le statut, la note (étoiles), et la progression épisodique.
// Deux modes de progression coexistent : global (sans saisons) et par saison.
// Les modifications sont envoyées à l'API au blur ou à la touche Entrée,
// pour éviter un appel réseau à chaque frappe clavier.

import { useState, useEffect } from 'react'
import { TypeBadge } from './ui/Badge'
import StarRating from './ui/StarRating'
import { updateSeasonProgress } from '../api/seasons'
import { STATUS_CHOICES } from '../constants'
import { useToast } from '../context/ToastContext'

export default function WatchlistCard({ entry, onStatusChange, onRating, onProgress, onRemove, onReload }) {
  const { addToast } = useToast()
  // Copie locale de la progression pour permettre la saisie libre avant commit
  const [localProgress, setLocalProgress] = useState(entry.progress)
  const [seasonsExpanded, setSeasonsExpanded] = useState(false)

  // Synchronise localProgress si entry.progress change depuis l'extérieur (ex: rechargement)
  useEffect(() => {
    setLocalProgress(entry.progress)
  }, [entry.progress])

  // Initialisation de la map saison → progression à partir des données de l'entrée
  const [seasonProgresses, setSeasonProgresses] = useState(() => {
    if (!entry.seasons) return {}
    const map = {}
    entry.seasons.forEach((sp) => { map[sp.season.id] = sp.progress })
    return map
  })

  const hasSeasons = entry.seasons && entry.seasons.length > 0

  // Valide et envoie la progression globale si elle a changé
  function commitProgress() {
    const val = Math.max(0, Math.min(entry.media.episodes ?? Infinity, localProgress))
    if (val !== entry.progress) {
      onProgress(entry, val)
    }
  }

  // Soumet la progression au blur quand l'utilisateur appuie sur Entrée
  function handleKeyDown(e) {
    if (e.key === 'Enter') {
      e.target.blur()
    }
  }

  // Valide et envoie la progression d'une saison spécifique au blur
  async function commitSeasonProgress(seasonId, maxEp) {
    const val = Math.max(0, Math.min(maxEp, seasonProgresses[seasonId] || 0))
    try {
      await updateSeasonProgress(entry.id, seasonId, val)
      // Recharge l'entrée parente pour mettre à jour la progression globale calculée
      if (onReload) onReload()
    } catch {
      addToast('Erreur lors de la mise à jour de la progression', 'error')
    }
  }

  return (
    <div className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden h-full">
      <div className="flex h-full">
        {/* Affiche le poster TMDB ou un placeholder si absent */}
        {entry.media.poster_path ? (
          <img
            src={entry.media.poster_path}
            alt={entry.media.title}
            className="w-40 self-stretch object-cover flex-shrink-0"
          />
        ) : (
          <div className="w-40 self-stretch bg-gray-700 flex items-center justify-center flex-shrink-0">
            <span className="text-gray-500 text-xs">N/A</span>
          </div>
        )}
        <div className="p-3 flex-1 min-w-0">
          <div className="flex items-start justify-between mb-2">
            <div className="min-w-0">
              <h3 className="font-semibold text-white text-sm truncate">{entry.media.title}</h3>
              <div className="flex items-center gap-2 mt-0.5">
                <TypeBadge type={entry.media.media_type} label={entry.media.type_label} />
                <span className="text-gray-400 text-xs">{entry.media.year || 'N/A'}</span>
              </div>
              {entry.media.director && (
                <div className="text-xs text-gray-500 mt-0.5 truncate">{entry.media.director}</div>
              )}
            </div>
            <button
              onClick={() => onRemove(entry)}
              className="text-red-400 hover:text-red-300 text-xs flex-shrink-0 ml-2"
            >
              Retirer
            </button>
          </div>

          <div className="space-y-2">
            {/* Changement de statut — déclenche onStatusChange dans la page parente */}
            <div>
              <label className="text-xs text-gray-400 block mb-1">Statut</label>
              <select
                value={entry.status}
                onChange={(e) => onStatusChange(entry, e.target.value)}
                className="bg-gray-700 border border-gray-600 rounded px-2 py-1 text-white text-sm w-full focus:outline-none focus:border-cyan-500"
              >
                {STATUS_CHOICES.map((s) => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-xs text-gray-400 block mb-1">Note</label>
              <StarRating
                value={entry.rating}
                onChange={(r) => onRating(entry, r)}
              />
            </div>

            {/* Progression simple (pas de saisons) */}
            {!hasSeasons && entry.media.episodes > 1 && (
              <div>
                <label className="text-xs text-gray-400 block mb-1">Progression</label>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    min="0"
                    max={entry.media.episodes}
                    value={localProgress}
                    onChange={(e) => setLocalProgress(parseInt(e.target.value) || 0)}
                    onBlur={commitProgress}
                    onKeyDown={handleKeyDown}
                    className="bg-gray-700 border border-gray-600 rounded px-2 py-1 text-white text-sm w-20 focus:outline-none focus:border-cyan-500"
                  />
                  <span className="text-gray-400 text-sm">/ {entry.media.episodes}</span>
                </div>
              </div>
            )}

            {/* Progression par saison — dépliable pour ne pas surcharger la carte */}
            {hasSeasons && (
              <div>
                <button
                  onClick={() => setSeasonsExpanded(!seasonsExpanded)}
                  className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center gap-1"
                >
                  <span>{seasonsExpanded ? '\u25BC' : '\u25B6'}</span>
                  Saisons ({entry.seasons.length}) - {entry.progress}/{entry.media.episodes} ep.
                </button>
                {seasonsExpanded && (
                  <div className="mt-2 space-y-1.5">
                    {entry.seasons.map((sp) => (
                      <div key={sp.season.id} className="flex items-center gap-2 text-xs">
                        <span className="text-gray-400 w-12 flex-shrink-0">S{sp.season.season_number}</span>
                        <input
                          type="number"
                          min="0"
                          max={sp.season.episode_count}
                          value={seasonProgresses[sp.season.id] ?? sp.progress}
                          onChange={(e) => setSeasonProgresses((prev) => ({
                            ...prev,
                            [sp.season.id]: parseInt(e.target.value) || 0,
                          }))}
                          onBlur={() => commitSeasonProgress(sp.season.id, sp.season.episode_count)}
                          onKeyDown={(e) => { if (e.key === 'Enter') e.target.blur() }}
                          className="bg-gray-700 border border-gray-600 rounded px-1.5 py-0.5 text-white text-xs w-14 focus:outline-none focus:border-cyan-500"
                        />
                        <span className="text-gray-500">/ {sp.season.episode_count}</span>
                        {sp.season.title && (
                          <span className="text-gray-500 truncate">{sp.season.title}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
