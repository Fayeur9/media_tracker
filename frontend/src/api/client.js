// client.js — Instance Axios partagée pour toutes les requêtes API.
// Le token JWT est attaché automatiquement depuis le localStorage à chaque requête.
// Un intercepteur 401 supprime le token et redirige vers /login si le token
// est expiré ou invalide — évite d'être bloqué en boucle sur des appels échoués.

import axios from 'axios'

const client = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// Intercepteur de requête : injecte le Bearer token si présent
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Intercepteur de réponse : en cas de 401 (token expiré/invalide),
// on supprime le token du localStorage et on redirige vers la page de connexion.
// On vérifie le pathname pour ne pas créer une boucle de redirections sur /login.
client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export default client
