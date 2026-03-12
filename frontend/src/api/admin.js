// admin.js — Appels API pour l'espace d'administration.
// Tous ces endpoints sont protégés par @admin_required côté serveur :
// un utilisateur sans rôle admin recevra une 403 même s'il connaît les URLs.
// La suppression d'utilisateur est une suppression douce (is_deleted = true),
// d'où l'existence d'un endpoint de restauration.

import client from './client'

// Récupère la liste paginée des utilisateurs avec filtres optionnels
export const getUsers = (params) =>
  client.get('/admin/users', { params })

// Modifie le rôle d'un utilisateur (user ↔ admin)
export const updateUserRole = (id, role) =>
  client.patch(`/admin/users/${id}/role`, { role })

// Suppression douce d'un utilisateur (is_deleted = true)
export const deleteUser = (id) =>
  client.delete(`/admin/users/${id}`)

// Restaure un compte utilisateur supprimé
export const restoreUser = (id) =>
  client.patch(`/admin/users/${id}/restore`)

// Statistiques globales de la plateforme (nombre d'utilisateurs, médias, etc.)
export const getStats = () =>
  client.get('/admin/stats')
