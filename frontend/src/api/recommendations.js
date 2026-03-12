// recommendations.js — Appels API pour le système de recommandations entre amis.
// Envoyer une recommandation déclenche la création du média local via TMDB si absent.
// Un message optionnel peut accompagner la recommandation.

import client from './client'

// Récupère les recommandations reçues par l'utilisateur connecté
export const getRecommendations = () =>
  client.get('/recommendations')

// Envoie une recommandation à un ami avec le média TMDB et un message optionnel
export const sendRecommendation = (friendId, tmdbId, mediaType, message) =>
  client.post('/recommendations', { friend_id: friendId, tmdb_id: tmdbId, media_type: mediaType, message })
