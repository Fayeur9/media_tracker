// tmdb.js — Appels API pour interroger TMDB via le backend.
// Le backend fait office de proxy : le token TMDB n'est jamais exposé au frontend.
// searchTmdb permet de filtrer par type (movie, series, anime) en plus du texte.
// getTmdbCredits est utilisé pour afficher la distribution sur la fiche détail.

import client from './client'

// Recherche des médias sur TMDB par texte libre, avec filtre de type optionnel
export const searchTmdb = (query, type = '', page = 1) =>
  client.get('/tmdb/search', { params: { query, type, page } })

// Récupère les détails complets d'un média TMDB (synopsis, genres, saisons…)
export const getTmdbDetails = (tmdbId, type = 'movie') =>
  client.get(`/tmdb/details/${tmdbId}`, { params: { type } })

// Récupère le casting et l'équipe technique d'un média TMDB
export const getTmdbCredits = (tmdbId, type = 'movie') =>
  client.get(`/tmdb/credits/${tmdbId}`, { params: { type } })
