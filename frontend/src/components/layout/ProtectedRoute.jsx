// ProtectedRoute.jsx — Garde de route pour les pages authentifiées.
// Redirige vers /login si l'utilisateur n'est pas connecté.
// Utilise le contexte Auth plutôt que le localStorage directement pour réagir
// aux déconnexions déclenchées depuis n'importe quel composant.
// Pendant le chargement initial (vérification du token), un spinner est affiché
// pour éviter un flash de redirection avant que l'état soit connu.

import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

export default function ProtectedRoute() {
  const { user, loading } = useAuth()

  // Attendre la résolution du token avant de décider de la redirection
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-900">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-cyan-500" />
      </div>
    )
  }

  // Aucun utilisateur en contexte → redirige sans laisser d'entrée dans l'historique
  if (!user) {
    return <Navigate to="/login" replace />
  }

  // Utilisateur authentifié → rend la route enfant (Layout + page)
  return <Outlet />
}
