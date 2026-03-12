// main.jsx — Point d'entrée de l'application React.
// StrictMode active les avertissements supplémentaires en développement
// (double invocation des effets, détection des APIs dépréciées).

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
