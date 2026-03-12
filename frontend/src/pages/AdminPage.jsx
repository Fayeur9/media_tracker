// Page d'administration : réservée aux utilisateurs avec le rôle "admin".
// Affiche les statistiques globales de la plateforme et permet de gérer les utilisateurs
// (recherche, changement de rôle, suppression soft et restauration).
// Un double garde protège la page : redirection JS en useEffect + rendu conditionnel.
import { useEffect, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { getUsers, updateUserRole, deleteUser, restoreUser, getStats } from '../api/admin'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import Badge, { TypeBadge } from '../components/ui/Badge'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import EmptyState from '../components/ui/EmptyState'
import Pagination from '../components/ui/Pagination'
import ConfirmDialog from '../components/ui/ConfirmDialog'

export default function AdminPage() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const navigate = useNavigate()

  const [stats, setStats] = useState(null)
  const [statsLoading, setStatsLoading] = useState(true)

  // État de la liste des utilisateurs
  const [users, setUsers] = useState([])
  const [usersLoading, setUsersLoading] = useState(true)
  const [usersSearch, setUsersSearch] = useState('')
  const [usersPage, setUsersPage] = useState(1)
  const [usersTotalPages, setUsersTotalPages] = useState(1)

  // confirmAction = { type, target } — centralise toutes les confirmations en un seul dialogue
  const [confirmAction, setConfirmAction] = useState(null)

  // Refs pour capturer les valeurs courantes dans les callbacks sans les lister comme dépendances
  // (évite de recréer les fonctions handleRoleChange etc. à chaque changement de search/page)
  const usersSearchRef = useRef(usersSearch)
  const usersPageRef = useRef(usersPage)

  usersSearchRef.current = usersSearch
  usersPageRef.current = usersPage

  // Redirection côté client si l'utilisateur n'est pas admin (sécurité UX en complément du backend)
  useEffect(() => {
    if (user && user.role !== 'admin') {
      navigate('/', { replace: true })
      addToast("Accès réservé aux administrateurs", 'error')
    }
  }, [user, navigate, addToast])

  function fetchUsers(search = '', page = 1) {
    setUsersLoading(true)
    const params = { page, per_page: 20 }
    if (search) params.search = search
    getUsers(params)
      .then((res) => {
        setUsers(res.data.results)
        setUsersTotalPages(res.data.pagination.total_pages)
        setUsersPage(res.data.pagination.page)
      })
      .catch(() => addToast('Erreur lors du chargement des utilisateurs', 'error'))
      .finally(() => setUsersLoading(false))
  }

  // Rafraîchit les stats après chaque action pour garder les compteurs à jour
  function refreshStats() {
    getStats().then((res) => setStats(res.data)).catch(() => {})
  }

  // Chargement initial : stats et liste des utilisateurs en parallèle
  useEffect(() => {
    if (user?.role !== 'admin') return
    getStats()
      .then((res) => setStats(res.data))
      .catch(() => addToast('Erreur lors du chargement des statistiques', 'error'))
      .finally(() => setStatsLoading(false))

    fetchUsers('', 1)
  }, [user?.role, addToast])

  function handleUsersSearch(e) {
    e.preventDefault()
    fetchUsers(usersSearch, 1)
  }

  // Toggle du rôle : admin -> user ou user -> admin
  async function handleRoleChange(target) {
    const newRole = target.role === 'admin' ? 'user' : 'admin'
    try {
      await updateUserRole(target.id, newRole)
      addToast(`Rôle de ${target.username} changé en ${newRole === 'admin' ? 'Administrateur' : 'Utilisateur'}`)
      // Utilise les refs pour avoir search/page courants sans les inclure dans les dépendances
      fetchUsers(usersSearchRef.current, usersPageRef.current)
      refreshStats()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors du changement de rôle', 'error')
    }
  }

  // Suppression soft : l'utilisateur est marqué is_deleted mais reste en base (restaurable)
  async function handleDeleteUser(target) {
    try {
      await deleteUser(target.id)
      addToast(`Utilisateur ${target.username} supprimé`)
      fetchUsers(usersSearchRef.current, usersPageRef.current)
      refreshStats()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la suppression', 'error')
    }
  }

  // Restauration d'un compte soft-deleted
  async function handleRestoreUser(target) {
    try {
      await restoreUser(target.id)
      addToast(`Utilisateur ${target.username} restauré`)
      fetchUsers(usersSearchRef.current, usersPageRef.current)
      refreshStats()
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la restauration', 'error')
    }
  }

  function openConfirm(action) {
    setConfirmAction(action)
  }

  // Point d'entrée unique pour l'exécution de toute action confirmée
  async function executeConfirm() {
    if (!confirmAction) return
    const { type, target } = confirmAction
    setConfirmAction(null)
    if (type === 'role') await handleRoleChange(target)
    else if (type === 'deleteUser') await handleDeleteUser(target)
    else if (type === 'restoreUser') await handleRestoreUser(target)
  }

  // Retourne les props du ConfirmDialog selon le type d'action en attente
  function getConfirmProps() {
    if (!confirmAction) return {}
    const { type, target } = confirmAction
    switch (type) {
      case 'role':
        return {
          title: 'Changer le rôle',
          message: `Changer le rôle de ${target.username} en ${target.role === 'admin' ? 'Utilisateur' : 'Administrateur'} ?`,
          confirmLabel: 'Confirmer',
          danger: false,
        }
      case 'deleteUser':
        return {
          title: 'Supprimer un utilisateur',
          message: `Supprimer l'utilisateur ${target.username} ? Cette action est réversible.`,
          confirmLabel: 'Supprimer',
          danger: true,
        }
      case 'restoreUser':
        return {
          title: 'Restaurer un utilisateur',
          message: `Restaurer l'utilisateur ${target.username} ?`,
          confirmLabel: 'Restaurer',
          danger: false,
        }
      default:
        return {}
    }
  }

  // Rendu conditionnel : null pendant la vérification du rôle pour éviter un flash d'UI
  if (user?.role !== 'admin') return null

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Administration</h1>

      {/* Cartes de statistiques globales */}
      {statsLoading ? (
        <LoadingSpinner size="sm" />
      ) : stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm">Utilisateurs</div>
            <div className="text-2xl font-bold text-white mt-1">{stats.total_users}</div>
          </div>
          <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm">Médias</div>
            <div className="text-2xl font-bold text-white mt-1">{stats.total_media}</div>
          </div>
          <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm">Entrées watchlist</div>
            <div className="text-2xl font-bold text-white mt-1">{stats.total_watchlist}</div>
          </div>
          <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
            <div className="text-gray-400 text-sm">Répartition</div>
            <div className="flex gap-2 mt-1">
              {stats.type_distribution && Object.entries(stats.type_distribution).map(([type, count]) => (
                <span key={type} className="text-xs text-gray-300">
                  <TypeBadge type={type} label={`${type === 'movie' ? 'Films' : type === 'series' ? 'Séries' : 'Anime'}: ${count}`} />
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Section gestion des utilisateurs */}
      <h2 className="text-lg font-semibold mb-4">Utilisateurs</h2>

      <form onSubmit={handleUsersSearch} className="bg-gray-800 rounded-lg p-4 mb-6">
        <div className="flex gap-3">
          <input
            type="text"
            placeholder="Rechercher par nom ou email..."
            value={usersSearch}
            onChange={(e) => setUsersSearch(e.target.value)}
            className="bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500 flex-1"
          />
          <button
            type="submit"
            className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors whitespace-nowrap"
          >
            Rechercher
          </button>
        </div>
      </form>

      {usersLoading && <LoadingSpinner />}

      {!usersLoading && users.length === 0 && (
        <EmptyState message="Aucun utilisateur trouvé." />
      )}

      {!usersLoading && users.length > 0 && (
        <>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-gray-700 text-gray-400">
                  <th className="py-3 px-4">Utilisateur</th>
                  <th className="py-3 px-4">Email</th>
                  <th className="py-3 px-4">Rôle</th>
                  <th className="py-3 px-4">Statut</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b border-gray-800 hover:bg-gray-800/50">
                    <td className="py-3 px-4 text-white font-medium">{u.username}</td>
                    <td className="py-3 px-4 text-gray-300">{u.email}</td>
                    <td className="py-3 px-4">
                      <Badge color={u.role === 'admin' ? 'cyan' : 'gray'}>
                        {u.role === 'admin' ? 'Admin' : 'Utilisateur'}
                      </Badge>
                    </td>
                    <td className="py-3 px-4">
                      <Badge color={u.is_deleted ? 'red' : 'green'}>
                        {u.is_deleted ? 'Supprimé' : 'Actif'}
                      </Badge>
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex gap-2 justify-end">
                        {/* L'admin ne peut pas modifier son propre rôle ou se supprimer */}
                        {u.id !== user.id && (
                          <button
                            onClick={() => openConfirm({ type: 'role', target: u })}
                            className="text-xs px-2 py-1 rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
                          >
                            {u.role === 'admin' ? 'Retirer admin' : 'Rendre admin'}
                          </button>
                        )}
                        {!u.is_deleted && u.id !== user.id && (
                          <button
                            onClick={() => openConfirm({ type: 'deleteUser', target: u })}
                            className="text-xs px-2 py-1 rounded bg-red-600/20 text-red-400 hover:bg-red-600/40 transition-colors"
                          >
                            Supprimer
                          </button>
                        )}
                        {/* Le bouton Restaurer n'apparaît que pour les comptes soft-deleted */}
                        {u.is_deleted && (
                          <button
                            onClick={() => openConfirm({ type: 'restoreUser', target: u })}
                            className="text-xs px-2 py-1 rounded bg-green-600/20 text-green-400 hover:bg-green-600/40 transition-colors"
                          >
                            Restaurer
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={usersPage} totalPages={usersTotalPages} onPageChange={(p) => fetchUsers(usersSearch, p)} />
        </>
      )}

      {/* Dialogue de confirmation unique pour toutes les actions destructives */}
      <ConfirmDialog
        open={!!confirmAction}
        onClose={() => setConfirmAction(null)}
        onConfirm={executeConfirm}
        {...getConfirmProps()}
      />
    </div>
  )
}
