// stats.js — Appel API pour les statistiques de l'utilisateur connecté.
// Renvoie les compteurs agrégés (médias par statut, temps de visionnage,
// genres préférés, note moyenne) calculés côté serveur.

import client from './client'

export const getStats = () =>
  client.get('/stats')
