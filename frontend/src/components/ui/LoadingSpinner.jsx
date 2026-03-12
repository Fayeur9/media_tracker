// LoadingSpinner.jsx — Indicateur de chargement circulaire.
// Trois tailles disponibles (sm, md, lg) pour s'adapter au contexte d'utilisation :
// petit pour les boutons, grand pour les pages entières en attente.

export default function LoadingSpinner({ size = 'md' }) {
  const sizes = { sm: 'h-5 w-5', md: 'h-8 w-8', lg: 'h-12 w-12' }
  return (
    <div className="flex justify-center py-8">
      <div className={`animate-spin rounded-full border-t-2 border-b-2 border-cyan-500 ${sizes[size]}`} />
    </div>
  )
}
