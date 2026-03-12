// Navbar.jsx — Barre de navigation principale de l'application.
// Le lien actif est détecté via useLocation pour éviter toute comparaison manuelle.
// Le lien Admin n'est rendu que pour les utilisateurs avec le rôle 'admin',
// avec un style distinctif (ambre) pour le différencier visuellement des entrées normales.

import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

// Entrées de navigation communes à tous les utilisateurs authentifiés
const NAV_ITEMS = [
  { path: '/', label: 'Accueil' },
  { path: '/catalogue', label: 'Catalogue' },
  { path: '/watchlist', label: 'Ma liste' },
  { path: '/tops', label: 'Tops' },
  { path: '/friends', label: 'Amis' },
  { path: '/activity', label: 'Activité' },
]

export default function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()

  return (
    <nav className="bg-gray-800 border-b border-gray-700" aria-label="Navigation principale">
      <div className="max-w-7xl mx-auto px-4">
        <div className="flex items-center justify-between h-14">
          <div className="flex items-center gap-1">
            <Link to="/" className="text-cyan-400 font-bold text-lg mr-6">
              MediaTracker
            </Link>
            {NAV_ITEMS.map((item) => {
              // La route "/" est exacte pour éviter qu'elle soit active partout
              const isActive = item.path === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(item.path)
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  aria-current={isActive ? 'page' : undefined}
                  className={`px-3 py-2 rounded text-sm transition-colors ${
                    isActive
                      ? 'bg-gray-700 text-white'
                      : 'text-gray-300 hover:bg-gray-700 hover:text-white'
                  }`}
                >
                  {item.label}
                </Link>
              )
            })}
            {/* Lien admin conditionnel — visible uniquement pour le rôle 'admin' */}
            {user?.role === 'admin' && (
              <Link
                to="/admin"
                aria-current={location.pathname.startsWith('/admin') ? 'page' : undefined}
                className={`px-3 py-2 rounded text-sm transition-colors border ${
                  location.pathname.startsWith('/admin')
                    ? 'bg-amber-600/20 text-amber-400 border-amber-500/50'
                    : 'text-amber-400 border-amber-500/30 hover:bg-amber-600/20 hover:border-amber-500/50'
                }`}
              >
                Admin
              </Link>
            )}
          </div>
          <div className="flex items-center gap-4">
            {/* Avatar ou initiale de l'utilisateur comme raccourci vers son profil */}
            <Link
              to="/profile"
              className="flex items-center gap-2 text-sm text-gray-300 hover:text-white transition-colors"
            >
              {user?.avatar ? (
                <img src={user.avatar} alt="" className="w-7 h-7 rounded-full object-cover" />
              ) : (
                <div className="w-7 h-7 rounded-full bg-gray-700 flex items-center justify-center text-xs text-gray-400 font-semibold">
                  {user?.username?.[0]?.toUpperCase()}
                </div>
              )}
              {user?.username}
            </Link>
            <button
              onClick={logout}
              className="text-sm text-gray-400 hover:text-red-400 transition-colors"
            >
              Déconnexion
            </button>
          </div>
        </div>
      </div>
    </nav>
  )
}
