// App.jsx — Point d'entrée du routage React.
// Les providers (Auth, Toast) enveloppent toute l'application pour que chaque
// composant puisse accéder au contexte d'authentification et aux notifications.
// L'imbrication ProtectedRoute > Layout permet de mutualiser la vérification
// d'accès et la structure visuelle sans les dupliquer dans chaque page.

import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import ProtectedRoute from './components/layout/ProtectedRoute'
import Layout from './components/layout/Layout'

import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import CataloguePage from './pages/CataloguePage'
import MediaDetailPage from './pages/MediaDetailPage'
import GenresPage from './pages/GenresPage'
import WatchlistPage from './pages/WatchlistPage'
import TopsPage from './pages/TopsPage'
import FriendsPage from './pages/FriendsPage'
import FriendProfilePage from './pages/FriendProfilePage'
import RecommendationsPage from './pages/RecommendationsPage'
import ActivityPage from './pages/ActivityPage'
import ProfilePage from './pages/ProfilePage'
import AdminPage from './pages/AdminPage'
import NotFoundPage from './pages/NotFoundPage'

function AdminRoute() {
  const { user } = useAuth()
  if (!user || user.role !== 'admin') return <Navigate to="/" replace />
  return <Outlet />
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
        <Routes>
          {/* Routes publiques — accessibles sans authentification */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Routes protégées — ProtectedRoute redirige vers /login si non connecté */}
          <Route element={<ProtectedRoute />}>
            {/* Layout fournit la Navbar et le conteneur centré pour toutes les pages */}
            <Route element={<Layout />}>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/catalogue" element={<CataloguePage />} />
              {/* :id → média local, :tmdbId → fiche TMDB pas encore dans le catalogue */}
              <Route path="/catalogue/:id" element={<MediaDetailPage />} />
              <Route path="/tmdb/:tmdbId" element={<MediaDetailPage />} />
              <Route path="/genres" element={<GenresPage />} />
              <Route path="/watchlist" element={<WatchlistPage />} />
              <Route path="/tops" element={<TopsPage />} />
              <Route path="/friends" element={<FriendsPage />} />
              <Route path="/friends/:id" element={<FriendProfilePage />} />
              <Route path="/recommendations" element={<RecommendationsPage />} />
              <Route path="/activity" element={<ActivityPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              {/* /admin protégé par rôle admin — AdminRoute redirige vers / si non admin */}
              <Route element={<AdminRoute />}>
                <Route path="/admin" element={<AdminPage />} />
              </Route>
            </Route>
          </Route>

          {/* 404 */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
