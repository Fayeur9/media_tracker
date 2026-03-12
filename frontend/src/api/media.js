// media.js — Appels API pour accéder au catalogue local de médias.
// Les médias sont créés automatiquement côté serveur via TMDB (jamais manuellement).
// searchMedia accepte des paramètres de filtre (q, type, genre, page…).

import client from './client'

// Recherche et filtre le catalogue local (supporte pagination et filtres)
export const searchMedia = (params) =>
  client.get('/media', { params })

// Récupère le détail d'un média par son identifiant local
export const getMedia = (id) =>
  client.get(`/media/${id}`)

// Récupère un média local à partir de son identifiant TMDB
// Utile pour vérifier si un résultat TMDB est déjà dans le catalogue
export const getMediaByTmdbId = (tmdbId) =>
  client.get(`/media/by-tmdb/${tmdbId}`)
