import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Toaster } from 'sonner'
import { ThemeProvider } from '@/hooks/useTheme'
import { AppRouter } from '@/app/routes'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider>
      <AppRouter />
      <Toaster richColors position="bottom-right" />
    </ThemeProvider>
  </StrictMode>,
)
