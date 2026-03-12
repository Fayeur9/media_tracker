// genres.js — Appels API pour la gestion des genres de médias.
// La création et suppression de genres sont réservées aux administrateurs
// (vérifiée côté serveur par @admin_required).

import client from './client'

// Récupère la liste complète des genres disponibles
export const getGenres = () =>
  client.get('/genres')

// Crée un nouveau genre — admin uniquement
export const createGenre = (name) =>
  client.post('/genres', { name })

// Supprime un genre — admin uniquement
export const deleteGenre = (id) =>
  client.delete(`/genres/${id}`)
