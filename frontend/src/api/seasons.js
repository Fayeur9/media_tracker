// seasons.js — Appels API pour les saisons et la progression par saison.
// Deux niveaux de granularité coexistent :
//   - getMediaSeasons : saisons du média (lecture seule, informationnel)
//   - getWatchlistSeasons / updateSeasonProgress : progression par saison dans la watchlist

import client from './client'

// Récupère les saisons d'un média (structure TMDB importée localement)
export const getMediaSeasons = (mediaId) =>
  client.get(`/media/${mediaId}/seasons`)

// Récupère la progression de l'utilisateur pour chaque saison d'une entrée watchlist
export const getWatchlistSeasons = (entryId) =>
  client.get(`/watchlist/${entryId}/seasons`)

// Met à jour la progression (épisodes vus) pour une saison spécifique
export const updateSeasonProgress = (entryId, seasonId, progress) =>
  client.patch(`/watchlist/${entryId}/seasons/${seasonId}/progress`, { progress })
