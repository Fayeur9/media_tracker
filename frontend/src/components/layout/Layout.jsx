// Layout.jsx — Gabarit principal des pages authentifiées.
// Intègre la barre de navigation et positionne le contenu des routes enfants
// via <Outlet />, ce qui évite de répéter la structure sur chaque page.

import { Outlet } from 'react-router-dom'
import Navbar from './Navbar'

export default function Layout() {
  return (
    <div className="min-h-screen bg-gray-900 text-gray-100">
      <Navbar />
      {/* Outlet rend la page active selon la route React Router */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
