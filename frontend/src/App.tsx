import { useQuery } from '@tanstack/react-query'
import { healthOptions } from './client/@tanstack/react-query.gen'

// Placeholder home screen: proves the full local loop works
// (browser → Vite proxy → FastAPI → Postgres) using the generated, typed client.
export default function App() {
  const health = useQuery({ ...healthOptions(), retry: false })

  let message: string
  let tone: string
  if (health.isPending) {
    message = 'Checking API…'
    tone = 'bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300'
  } else if (health.isSuccess) {
    message = `API ${health.data.status} · database ${health.data.database}`
    tone = 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
  } else {
    message = 'API unreachable or database down'
    tone = 'bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300'
  }

  return (
    <main className="min-h-dvh bg-white px-4 py-10 text-zinc-900 dark:bg-zinc-950 dark:text-zinc-100">
      <div className="mx-auto max-w-md space-y-4">
        <h1 className="text-2xl font-semibold">Gym Manager</h1>
        <p className={`rounded-lg px-4 py-3 text-sm ${tone}`}>{message}</p>
      </div>
    </main>
  )
}
