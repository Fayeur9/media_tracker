// StarRating.jsx — Sélecteur de note sur 10 (par demi-étoile) et affichage en lecture seule.
// Le remplissage partiel est rendu via un clipPath SVG, ce qui évite d'avoir
// deux icônes distinctes pour les demi-étoiles.
// Sans prop `onChange`, le composant passe en mode lecture seule (pas d'interactivité).
// useId() garantit des identifiants clipPath uniques même si plusieurs instances
// coexistent sur la même page.

import { useState, useId } from 'react'

// Chemin SVG de l'étoile — partagé entre les instances Star pour éviter la répétition
const STAR_PATH =
  'M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z'

// Calcule le pourcentage de remplissage d'une étoile selon la note et son index
function getFill(value, starIndex) {
  if (value >= starIndex) return 100       // étoile pleine
  if (value >= starIndex - 0.5) return 50  // demi-étoile
  return 0                                  // étoile vide
}

// Composant SVG d'une seule étoile avec remplissage partiel via clipPath
function Star({ fill, id, size = 'w-5 h-5' }) {
  return (
    <svg viewBox="0 0 24 24" className={`${size} flex-shrink-0`}>
      {/* Fond gris constant de l'étoile */}
      <path d={STAR_PATH} fill="#374151" />
      {fill > 0 && (
        <>
          {/* clipPath masque la portion jaune selon le taux de remplissage */}
          <clipPath id={id}>
            <rect x="0" y="0" width={`${fill}%`} height="100%" />
          </clipPath>
          <path d={STAR_PATH} fill="#EAB308" clipPath={`url(#${id})`} />
        </>
      )}
    </svg>
  )
}

export default function StarRating({ value, onChange, max = 10 }) {
  // Préfixe unique pour les id SVG, requis quand plusieurs instances coexistent
  const prefix = useId()
  const [hoverValue, setHoverValue] = useState(null)

  // Mode lecture seule : pas de callback onChange fourni
  if (!onChange) {
    if (!value) return <span className="text-gray-500 text-sm">Non noté</span>
    return (
      <div className="flex items-center gap-0.5">
        {Array.from({ length: max }, (_, i) => (
          <Star
            key={i}
            fill={getFill(value, i + 1)}
            id={`${prefix}-ro-${i}`}
            size="w-4 h-4"
          />
        ))}
        <span className="text-yellow-400 font-medium ml-1.5 text-sm">{value}/10</span>
      </div>
    )
  }

  // La valeur affichée au survol prend le dessus sur la valeur sauvegardée
  const display = hoverValue ?? value ?? 0

  // Détecte si le curseur est sur la moitié gauche ou droite de l'étoile
  function handleMouseMove(e, starIndex) {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    setHoverValue(x < rect.width / 2 ? starIndex - 0.5 : starIndex)
  }

  function handleClick(e, starIndex) {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - rect.left
    const newRating = x < rect.width / 2 ? starIndex - 0.5 : starIndex
    onChange(newRating)
  }

  return (
    <div className="flex items-center gap-0.5" onMouseLeave={() => setHoverValue(null)}>
      {Array.from({ length: max }, (_, i) => {
        const starIndex = i + 1
        return (
          <div
            key={i}
            className="cursor-pointer"
            onMouseMove={(e) => handleMouseMove(e, starIndex)}
            onClick={(e) => handleClick(e, starIndex)}
          >
            <Star
              fill={getFill(display, starIndex)}
              id={`${prefix}-${i}`}
              size="w-5 h-5"
            />
          </div>
        )
      })}
      <span className="text-yellow-400 font-medium ml-2 text-sm min-w-[3rem]">
        {display > 0 ? `${display}/10` : ''}
      </span>
    </div>
  )
}
