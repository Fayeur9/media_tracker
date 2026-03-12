// auth.js — Appels API liés à l'authentification (connexion et inscription).
// Ces routes sont publiques : elles ne nécessitent pas de token JWT.

import client from './client'

// Authentifie un utilisateur existant et renvoie un token JWT
export const login = (username, password) =>
  client.post('/auth/login', { username, password })

// Crée un nouveau compte utilisateur
export const register = (username, email, password) =>
  client.post('/auth/register', { username, email, password })
