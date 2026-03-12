// watchlist.js — Appels API pour gérer la liste de suivi de l'utilisateur.
// L'ajout se fait via TMDB (tmdb_id + media_type) ou via un ID local (media_id).
// Les mises à jour de statut, note et progression sont des PATCH distincts
// pour permettre des modifications indépendantes sans surcharger la requête.

import client from './client'

// Récupère la watchlist avec filtres optionnels (statut, type, page…)
export const getWatchlist = (params) =>
  client.get('/watchlist', { params })

// Renvoie uniquement les IDs locaux des médias dans la watchlist
// Utilisé pour détecter rapidement si un média est déjà suivi
export const getWatchlistMediaIds = () =>
  client.get('/watchlist/media-ids')

// Renvoie uniquement les IDs TMDB des médias dans la watchlist
export const getWatchlistTmdbIds = () =>
  client.get('/watchlist/tmdb-ids')

// Ajoute un média via son ID TMDB — le serveur crée le média local si besoin
export const addToWatchlist = (tmdbId, mediaType) =>
  client.post('/watchlist', { tmdb_id: tmdbId, media_type: mediaType })

// Ajoute un média déjà présent dans le catalogue local (ex. recommandation reçue)
export const addToWatchlistById = (mediaId) =>
  client.post('/watchlist', { media_id: mediaId })

export const updateStatus = (entryId, status) =>
  client.patch(`/watchlist/${entryId}/status`, { status })

export const updateRating = (entryId, rating) =>
  client.patch(`/watchlist/${entryId}/rating`, { rating })

export const updateProgress = (entryId, progress) =>
  client.patch(`/watchlist/${entryId}/progress`, { progress })

// Suppression douce côté serveur (is_deleted = true)
export const removeFromWatchlist = (entryId) =>
  client.delete(`/watchlist/${entryId}`)
