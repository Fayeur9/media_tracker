// tops.js — Appels API pour le système de classements personnels.
// Deux dimensions de classement coexistent :
//   - Global : tous types de médias confondus
//   - Par type : films, séries ou anime séparément
// set* insère ou déplace une entrée à une position donnée (les autres sont décalées).
// getUnranked* récupère les entrées éligibles non encore classées pour les proposer.

import client from './client'

// Classement global de l'utilisateur (tous types confondus)
export const getGlobalTop = () =>
  client.get('/tops/global')

// Classement par type de média (movie, series, anime)
export const getTypeTop = (mediaType) =>
  client.get(`/tops/type/${mediaType}`)

// Positionne une entrée dans le classement global à une position donnée
export const setGlobalRank = (entryId, position) =>
  client.put(`/tops/global/${entryId}`, { position })

// Retire une entrée du classement global
export const removeGlobalRank = (entryId) =>
  client.delete(`/tops/global/${entryId}`)

// Positionne une entrée dans le classement par type
export const setTypeRank = (entryId, position) =>
  client.put(`/tops/type/${entryId}`, { position })

// Retire une entrée du classement par type
export const removeTypeRank = (entryId) =>
  client.delete(`/tops/type/${entryId}`)

// Entrées complétées non encore classées dans le top global
export const getUnrankedGlobal = () =>
  client.get('/tops/unranked-global')

// Entrées complétées non encore classées dans le top par type
export const getUnrankedType = (mediaType) =>
  client.get(`/tops/unranked-type/${mediaType}`)
