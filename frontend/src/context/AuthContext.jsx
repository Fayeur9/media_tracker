// AuthContext.jsx — Contexte global d'authentification.
// Stocke le token JWT dans le localStorage et l'utilisateur courant en mémoire.
// Au montage, le token existant est relu pour restaurer la session sans reconnexion.
// Si le token est invalide (API renvoie une erreur), il est supprimé proprement.
// Expose : user, token, loading, login, logout, updateUser, updateToken.

import { createContext, useContext, useEffect, useState } from 'react'
import { getProfile } from '../api/profile'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(null)
  // loading = true tant que la vérification initiale du token n'est pas terminée,
  // ce qui empêche ProtectedRoute de rediriger prématurément vers /login
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    // Restaure la session depuis le localStorage au premier chargement
    const savedToken = localStorage.getItem('token')
    if (savedToken) {
      setToken(savedToken)
      getProfile()
        .then((res) => setUser(res.data.user))
        // Token expiré ou révoqué (401) → on nettoie ; erreur réseau → on laisse le token
        .catch((error) => {
          if (error.response?.status === 401) {
            localStorage.removeItem('token')
            setUser(null)
            setToken(null)
          }
        })
        .finally(() => setLoading(false))
    } else {
      setLoading(false)
    }
  }, [])

  // Persiste le token et met à jour l'état après une connexion réussie
  function login(newToken, userData) {
    localStorage.setItem('token', newToken)
    setToken(newToken)
    setUser(userData)
  }

  // Supprime token et utilisateur — déclenche la redirection via ProtectedRoute
  function logout() {
    localStorage.removeItem('token')
    setToken(null)
    setUser(null)
  }

  // Permet de mettre à jour les données utilisateur sans reconnexion (ex. changement d'email)
  function updateUser(updatedUser) {
    setUser(updatedUser)
  }

  // Permet de remplacer le token sans déconnecter (ex. rotation de token)
  function updateToken(newToken) {
    localStorage.setItem('token', newToken)
    setToken(newToken)
  }

  return (
    <AuthContext.Provider value={{ user, token, loading, login, logout, updateUser, updateToken }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
