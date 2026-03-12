// activity.js — Appels API pour le fil d'activité.
// Deux flux distincts sont disponibles :
//   - getMyActivity : actions de l'utilisateur connecté
//   - getFriendsActivity : actions agrégées de tous ses amis
// Les deux endpoints supportent la pagination pour limiter la charge réseau.

import client from './client'

// Activité récente des amis de l'utilisateur connecté (flux social)
export const getFriendsActivity = (page = 1, perPage = 20) =>
  client.get('/activity/friends', { params: { page, per_page: perPage } })

// Historique personnel des actions de l'utilisateur connecté
export const getMyActivity = (page = 1, perPage = 20) =>
  client.get('/activity/me', { params: { page, per_page: perPage } })
