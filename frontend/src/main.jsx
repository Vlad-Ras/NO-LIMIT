import { createRoot } from 'react-dom/client'
import '@fontsource-variable/golos-text'
import '@fontsource-variable/unbounded'
import './styles/global.css'
import './styles/layout.css'
import App from './App'

createRoot(document.getElementById('root')).render(<App />)
