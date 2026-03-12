// ConfirmDialog.jsx — Boîte de dialogue de confirmation générique.
// Construit sur Modal pour hériter de la gestion Échap, du scroll lock et de l'aria.
// La prop `danger` bascule la couleur du bouton de confirmation en rouge,
// signalant visuellement les actions destructrices (suppression, etc.).

import Modal from './Modal'

export default function ConfirmDialog({ open, onClose, onConfirm, title, message, confirmLabel = 'Confirmer', danger = false }) {
  return (
    <Modal open={open} onClose={onClose} title={title}>
      <p className="text-gray-300 mb-6">{message}</p>
      <div className="flex justify-end gap-3">
        <button
          onClick={onClose}
          className="px-4 py-2 rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
        >
          Annuler
        </button>
        {/* Bouton rouge pour les actions destructrices, cyan pour les confirmations normales */}
        <button
          onClick={onConfirm}
          className={`px-4 py-2 rounded font-medium transition-colors ${
            danger
              ? 'bg-red-600 text-white hover:bg-red-700'
              : 'bg-cyan-600 text-white hover:bg-cyan-700'
          }`}
        >
          {confirmLabel}
        </button>
      </div>
    </Modal>
  )
}
