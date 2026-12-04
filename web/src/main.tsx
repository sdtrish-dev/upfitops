import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import './index.css'
import App from './App.tsx'
import { ErrorBoundary } from './ErrorBoundary'
import { ToastProvider } from './toast/ToastProvider'

const queryClient = new QueryClient({
  defaultOptions: {
    // Free-tier hosts sleep: keep retrying quietly while the API wakes up.
    queries: { retry: 3, retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 8000) },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <ErrorBoundary>
          <App />
        </ErrorBoundary>
      </ToastProvider>
    </QueryClientProvider>
  </StrictMode>,
)
