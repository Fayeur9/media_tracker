// Page 404 : affichée par React Router pour toute route non reconnue.
// Aucun appel API — page entièrement statique.
import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <div className="min-h-screen bg-gray-900 flex items-center justify-center text-center">
      <div>
        <h1 className="text-6xl font-bold text-gray-700 mb-4">404</h1>
        <p className="text-gray-400 mb-6">Page introuvable</p>
        <Link
          to="/"
          className="bg-cyan-600 text-white px-6 py-2 rounded hover:bg-cyan-700 transition-colors"
        >
          Retour à l&apos;accueil
        </Link>
      </div>
    </div>
  )
}
