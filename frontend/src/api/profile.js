// profile.js — Appels API pour la gestion du compte de l'utilisateur connecté.
// Le changement de mot de passe invalide tous les tokens existants côté serveur
// (token_version incrémentée), ce qui force la reconnexion sur les autres appareils.
// L'upload d'avatar utilise multipart/form-data — le Content-Type est surchargé
// pour que le navigateur calcule correctement le boundary.

import client from './client'

// Récupère le profil complet de l'utilisateur connecté (données + stats)
export const getProfile = () =>
  client.get('/profile')

// Change le mot de passe — invalide tous les JWT existants après succès
export const changePassword = (currentPassword, newPassword) =>
  client.patch('/profile/password', { current_password: currentPassword, new_password: newPassword })

export const changeEmail = (email) =>
  client.patch('/profile/email', { email })

// Suppression de compte — requiert le mot de passe pour confirmation
export const deleteAccount = (password) =>
  client.delete('/profile', { data: { password } })

// Envoie le fichier avatar en multipart ; le Content-Type est surchargé pour le boundary
export const uploadAvatar = (file) => {
  const formData = new FormData()
  formData.append('avatar', file)
  return client.post('/profile/avatar', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const deleteAvatar = () =>
  client.delete('/profile/avatar')
