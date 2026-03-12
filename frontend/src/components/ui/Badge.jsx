// Badge.jsx — Composant d'étiquette colorée réutilisable.
// Trois composants sont exportés :
//   - Badge        : badge générique, couleur passée en prop
//   - StatusBadge  : badge dont la couleur dépend du statut watchlist
//   - TypeBadge    : badge dont la couleur dépend du type de média (film, série, anime)
// Les mappings de couleur centralisent la correspondance valeur → style Tailwind.

// Palette de couleurs disponibles pour les badges
const COLORS = {
  cyan: 'bg-cyan-500/20 text-cyan-400',
  green: 'bg-green-500/20 text-green-400',
  yellow: 'bg-yellow-500/20 text-yellow-400',
  red: 'bg-red-500/20 text-red-400',
  purple: 'bg-purple-500/20 text-purple-400',
  gray: 'bg-gray-500/20 text-gray-400',
}

// Correspondance statut watchlist → couleur de badge
const STATUS_COLORS = {
  plan_to_watch: 'gray',
  watching: 'cyan',
  completed: 'green',
  on_hold: 'yellow',
  dropped: 'red',
}

// Correspondance type de média → couleur de badge
const TYPE_COLORS = {
  movie: 'purple',
  series: 'cyan',
  anime: 'yellow',
}

export default function Badge({ children, color = 'gray' }) {
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${COLORS[color] || COLORS.gray}`}>
      {children}
    </span>
  )
}

export function StatusBadge({ status, label }) {
  return <Badge color={STATUS_COLORS[status] || 'gray'}>{label || status}</Badge>
}

export function TypeBadge({ type, label }) {
  return <Badge color={TYPE_COLORS[type] || 'gray'}>{label || type}</Badge>
}
