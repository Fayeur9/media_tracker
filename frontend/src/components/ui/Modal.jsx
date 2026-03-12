// Modal.jsx — Fenêtre modale générique accessible.
// Quatre comportements d'accessibilité sont gérés :
//   - Fermeture via la touche Échap (listener sur document)
//   - Blocage du scroll de la page pendant l'ouverture (overflow hidden sur body)
//   - Attributs aria-modal et role="dialog" pour les lecteurs d'écran
//   - Focus trap : le focus reste dans la modale (Tab/Shift+Tab cycliques), restauré à la fermeture
// Le clic sur l'overlay (fond sombre) ferme aussi la modale.

import { useEffect, useRef } from 'react'

export default function Modal({ open, onClose, title, children }) {
  const modalRef = useRef(null)

  useEffect(() => {
    if (!open) return

    // Écoute la touche Échap pour fermer sans cliquer
    function handleKeyDown(e) {
      if (e.key === 'Escape') onClose()
    }

    document.addEventListener('keydown', handleKeyDown)
    // Empêche le défilement de la page derrière la modale
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = ''
    }
  }, [open, onClose])

  // Focus trap : piège le focus dans la modale et le restaure à la fermeture
  useEffect(() => {
    if (!open) return

    const previouslyFocused = document.activeElement

    const FOCUSABLE = [
      'a[href]',
      'button:not([disabled])',
      'input:not([disabled])',
      'select:not([disabled])',
      'textarea:not([disabled])',
      '[tabindex]:not([tabindex="-1"])',
    ].join(', ')

    const modalEl = modalRef.current
    if (!modalEl) return

    const focusable = Array.from(modalEl.querySelectorAll(FOCUSABLE))
    const first = focusable[0]
    const last = focusable[focusable.length - 1]

    // Met le focus sur le premier élément interactif de la modale
    first?.focus()

    function handleTab(e) {
      if (e.key !== 'Tab') return
      if (focusable.length === 0) { e.preventDefault(); return }

      if (e.shiftKey) {
        // Shift+Tab depuis le premier → aller au dernier
        if (document.activeElement === first) {
          e.preventDefault()
          last?.focus()
        }
      } else {
        // Tab depuis le dernier → revenir au premier
        if (document.activeElement === last) {
          e.preventDefault()
          first?.focus()
        }
      }
    }

    document.addEventListener('keydown', handleTab)
    return () => {
      document.removeEventListener('keydown', handleTab)
      // Restaure le focus sur l'élément actif avant l'ouverture de la modale
      previouslyFocused?.focus()
    }
  }, [open])

  // Ne rien rendre si la modale est fermée (évite un nœud DOM inutile)
  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center" role="dialog" aria-modal="true">
      {/* Overlay : clic ferme la modale */}
      <div className="fixed inset-0 bg-black/60" onClick={onClose} />
      <div ref={modalRef} className="relative bg-gray-800 rounded-lg shadow-xl max-w-lg w-full mx-4 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <h3 className="text-lg font-semibold">{title}</h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white text-xl leading-none"
            aria-label="Fermer"
          >
            &times;
          </button>
        </div>
        <div className="p-4">{children}</div>
      </div>
    </div>
  )
}
