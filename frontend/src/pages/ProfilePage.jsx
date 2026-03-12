// Page profil : gestion du compte utilisateur connecté.
// Permet de modifier l'avatar, le mot de passe, l'email,
// et de supprimer définitivement son compte (avec confirmation par mot de passe).
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getProfile, changePassword, changeEmail, deleteAccount, uploadAvatar, deleteAvatar } from '../api/profile'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import LoadingSpinner from '../components/ui/LoadingSpinner'
import Modal from '../components/ui/Modal'

export default function ProfilePage() {
  const { user, updateUser, updateToken, logout } = useAuth()
  const { addToast } = useToast()
  const navigate = useNavigate()
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)

  // État du formulaire de changement de mot de passe
  const [currentPwd, setCurrentPwd] = useState('')
  const [newPwd, setNewPwd] = useState('')

  // État du formulaire de changement d'email
  const [newEmail, setNewEmail] = useState('')

  // Ref sur l'input file caché — déclenché par un clic sur l'avatar
  const fileInputRef = useRef(null)
  const [avatarLoading, setAvatarLoading] = useState(false)

  // État du dialogue de suppression de compte
  const [showDelete, setShowDelete] = useState(false)
  const [deletePwd, setDeletePwd] = useState('')
  const [deleteErr, setDeleteErr] = useState('')
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    getProfile()
      .then((res) => setProfile(res.data))
      .catch(() => addToast('Erreur lors du chargement du profil', 'error'))
      .finally(() => setLoading(false))
  }, [addToast])

  async function handleAvatarChange(e) {
    const file = e.target.files?.[0]
    if (!file) return
    setAvatarLoading(true)
    try {
      const res = await uploadAvatar(file)
      // Met à jour à la fois le contexte global (Navbar) et l'état local (affichage)
      updateUser(res.data.user)
      setProfile((p) => ({ ...p, user: res.data.user }))
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors du changement d\'avatar', 'error')
    }
    setAvatarLoading(false)
  }

  async function handleAvatarDelete() {
    setAvatarLoading(true)
    try {
      const res = await deleteAvatar()
      updateUser(res.data.user)
      setProfile((p) => ({ ...p, user: res.data.user }))
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur lors de la suppression de l\'avatar', 'error')
    }
    setAvatarLoading(false)
  }

  async function handleChangePassword(e) {
    e.preventDefault()
    try {
      const res = await changePassword(currentPwd, newPwd)
      // Le backend invalide l'ancien token (versionnage) et renvoie un nouveau token
      // à stocker immédiatement pour éviter une déconnexion involontaire
      if (res.data.token) updateToken(res.data.token)
      addToast('Mot de passe modifié avec succès')
      setCurrentPwd('')
      setNewPwd('')
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur', 'error')
    }
  }

  async function handleChangeEmail(e) {
    e.preventDefault()
    try {
      const res = await changeEmail(newEmail)
      addToast('Email modifié avec succès')
      updateUser(res.data.user)
      setProfile((p) => ({ ...p, user: res.data.user }))
      setNewEmail('')
    } catch (err) {
      addToast(err.response?.data?.error || 'Erreur', 'error')
    }
  }

  async function handleDelete() {
    setDeleteErr('')
    setDeleting(true)
    try {
      await deleteAccount(deletePwd)
      // Suppression réussie : on déconnecte et on redirige vers le login
      logout()
      navigate('/login')
    } catch (err) {
      setDeleteErr(err.response?.data?.error || 'Erreur')
    } finally {
      setDeleting(false)
    }
  }

  if (loading) return <LoadingSpinner />
  if (!profile) return null

  const avatarUrl = profile.user.avatar

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-6 text-center">Mon profil</h1>

      {/* Avatar + Infos générales */}
      <div className="bg-gray-800 rounded-lg p-6 mb-6">
        <div className="flex flex-col items-center mb-5">
          {/* Survol de l'avatar affiche un overlay "Modifier" — l'input file reste caché */}
          <div className="relative group">
            {avatarUrl ? (
              <img
                src={avatarUrl}
                alt="Avatar"
                className="w-24 h-24 rounded-full object-cover border-2 border-gray-600"
              />
            ) : (
              <div className="w-24 h-24 rounded-full bg-gray-700 border-2 border-gray-600 flex items-center justify-center">
                <span className="text-3xl text-gray-400">{profile.user.username[0]?.toUpperCase()}</span>
              </div>
            )}
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={avatarLoading}
              className="absolute inset-0 rounded-full bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center text-white text-xs"
            >
              {avatarLoading ? '...' : 'Modifier'}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleAvatarChange}
            />
          </div>
          {avatarUrl && (
            <button
              onClick={handleAvatarDelete}
              disabled={avatarLoading}
              className="text-xs text-gray-500 hover:text-red-400 mt-2 transition-colors"
            >
              Supprimer la photo
            </button>
          )}
        </div>
        <div className="space-y-2 text-sm">
          <Row label="Nom d'utilisateur" value={profile.user.username} />
          <Row label="Email" value={profile.user.email} />
          {/* Code ami mis en évidence car partagé avec d'autres utilisateurs */}
          <Row
            label="Code ami"
            value={profile.user.friend_code}
            highlight
            onCopy={(val) => {
              navigator.clipboard.writeText(val)
              addToast('Code ami copié !', 'success')
            }}
          />
          <Row label="Inscrit le" value={profile.user.created_at ? new Date(profile.user.created_at).toLocaleDateString('fr-FR') : 'N/A'} />
          <div className="border-t border-gray-700 my-2" />
          <Row label="Amis" value={profile.friends_count} />
          <Row label="Médias en liste" value={profile.media_count} />
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-3">Changer le mot de passe</h2>
        <form onSubmit={handleChangePassword} className="space-y-3">
          <input
            type="password"
            value={currentPwd}
            onChange={(e) => setCurrentPwd(e.target.value)}
            placeholder="Mot de passe actuel"
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
            required
          />
          <input
            type="password"
            value={newPwd}
            onChange={(e) => setNewPwd(e.target.value)}
            placeholder="Nouveau mot de passe (min 8 caractères)"
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
            required
            minLength={8}
          />
          <button type="submit" className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors">
            Modifier
          </button>
        </form>
      </div>

      <div className="bg-gray-800 rounded-lg p-4 mb-6">
        <h2 className="font-semibold mb-3">Modifier l&apos;email</h2>
        <form onSubmit={handleChangeEmail} className="flex gap-2">
          <input
            type="email"
            value={newEmail}
            onChange={(e) => setNewEmail(e.target.value)}
            placeholder="Nouvel email"
            className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-cyan-500"
            required
          />
          <button type="submit" className="bg-cyan-600 text-white px-4 py-2 rounded text-sm hover:bg-cyan-700 transition-colors">
            Modifier
          </button>
        </form>
      </div>

      {/* Zone dangereuse : suppression de compte — visuellement séparée avec bordure rouge */}
      <div className="bg-gray-800 rounded-lg p-4 border border-red-900/30">
        <h2 className="font-semibold text-red-400 mb-2">Supprimer mon compte</h2>
        <p className="text-gray-400 text-sm mb-3">Cette action est irréversible. Toutes vos données seront supprimées.</p>
        <button
          onClick={() => setShowDelete(true)}
          className="bg-red-600 text-white px-4 py-2 rounded text-sm hover:bg-red-700 transition-colors"
        >
          Supprimer mon compte
        </button>
      </div>

      {/* Modal de confirmation : exige le mot de passe pour éviter la suppression accidentelle */}
      <Modal open={showDelete} onClose={() => { setShowDelete(false); setDeletePwd('') }} title="Confirmer la suppression">
        <p className="text-gray-300 text-sm mb-4">Entrez votre mot de passe pour confirmer.</p>
        <input
          type="password"
          value={deletePwd}
          onChange={(e) => setDeletePwd(e.target.value)}
          placeholder="Mot de passe"
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white text-sm mb-4 focus:outline-none focus:border-red-500"
        />
        {deleteErr && <p className="text-red-400 text-sm mb-4">{deleteErr}</p>}
        <div className="flex justify-end gap-3">
          <button
            onClick={() => setShowDelete(false)}
            className="px-4 py-2 rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
          >
            Annuler
          </button>
          <button
            onClick={handleDelete}
            disabled={deleting}
            className="px-4 py-2 rounded bg-red-600 text-white hover:bg-red-700 font-medium transition-colors disabled:opacity-50"
          >
            {deleting ? 'Suppression...' : 'Supprimer définitivement'}
          </button>
        </div>
      </Modal>
    </div>
  )
}

// Ligne clé/valeur réutilisable pour les informations du profil
// highlight = mise en forme monospace verte (utilisé pour le code ami)
function Row({ label, value, highlight, onCopy }) {
  return (
    <div className="flex justify-between">
      <span className="text-gray-400">{label}</span>
      {highlight ? (
        <span
          className="flex items-center gap-1 text-green-400 font-mono font-bold cursor-pointer hover:text-green-300 transition-colors"
          title="Cliquer pour copier"
          onClick={() => onCopy?.(value)}
        >
          {value}
          <svg xmlns="http://www.w3.org/2000/svg" className="w-3.5 h-3.5 opacity-70" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
          </svg>
        </span>
      ) : (
        <span className="font-medium">{value}</span>
      )}
    </div>
  )
}
