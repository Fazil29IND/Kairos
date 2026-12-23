import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter/index.css'
import '@fontsource-variable/jetbrains-mono/index.css'
import './styles/index.css'
import './styles/labs.css'
import App from './App'

createRoot(document.getElementById('root')!).render(<App />)
