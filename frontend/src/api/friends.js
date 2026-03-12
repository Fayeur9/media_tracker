// friends.js — Appels API pour la gestion du réseau social (amis).
// L'ajout d'un ami se fait via un code unique généré côté serveur,
// ce qui évite d'exposer des emails ou des IDs dans le flux d'invitation.
// La suppression d'une amitié est bidirectionnelle côté serveur.

import client from './client'

// Récupère la liste des amis de l'utilisateur connecté
export const getFriends = () =>
  client.get('/friends')

// Récupère le code d'invitation personnel de l'utilisateur
export const getFriendCode = () =>
  client.get('/friends/code')

// Ajoute un ami en utilisant son code d'invitation unique
export const addFriend = (friendCode) =>
  client.post('/friends', { friend_code: friendCode })

// Récupère le profil public d'un ami (watchlist, stats, tops)
export const getFriendProfile = (friendId) =>
  client.get(`/friends/${friendId}/profile`)

// Retire un ami — supprime les deux entrées Friendship côté serveur
export const removeFriend = (friendId) =>
  client.delete(`/friends/${friendId}`)
