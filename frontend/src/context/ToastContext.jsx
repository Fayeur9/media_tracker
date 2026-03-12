// ToastContext.jsx — Système de notifications toast global.
// Les toasts sont rendus directement dans ce Provider pour être accessibles
// depuis n'importe quelle page sans prop drilling.
// Chaque toast disparaît automatiquement après `duration` ms.
// Un clic dessus le ferme immédiatement.
// addToast et removeToast sont mémoïsés avec useCallback pour éviter
// de déclencher des re-renders inutiles dans les composants consommateurs.

import { createContext, useCallback, useContext, useState } from 'react'

const ToastContext = createContext(null)

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  // Ajoute un toast et planifie sa suppression automatique
  const addToast = useCallback((message, type = 'success', duration = 3000) => {
    // L'id combine Date.now() et un random pour éviter les collisions lors d'ajouts rapides
    const id = Date.now() + Math.random()
    setToasts((prev) => [...prev, { id, message, type }])
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, duration)
  }, [])

  const removeToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  return (
    <ToastContext.Provider value={{ addToast }}>
      {children}
      {/* Zone de toasts : positionnée en bas à droite, par-dessus tout le reste */}
      <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm">
        {toasts.map((t) => (
          <div
            key={t.id}
            onClick={() => removeToast(t.id)}
            className={`px-4 py-3 rounded-lg shadow-lg text-sm cursor-pointer animate-slide-in ${
              t.type === 'success'
                ? 'bg-green-600/90 text-white'
                : t.type === 'error'
                  ? 'bg-red-600/90 text-white'
                  : 'bg-gray-700/90 text-gray-200'
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export const useToast = () => useContext(ToastContext)
