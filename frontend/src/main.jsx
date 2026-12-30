import { StrictMode, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import { signIn, signOut } from './api/client'

function OwnerWorkspace() {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function unlock(event) {
    event.preventDefault()
    const input = event.currentTarget.elements.access
    const value = input.value.trim()
    input.value = ''
    setBusy(true)
    setError('')
    try {
      await signIn(value)
      setOpen(true)
    } catch (e) {
      setError(e.response?.status === 401 ? 'The access key was rejected.' : 'Could not reach the private API. Check the service address and readiness.')
    } finally { setBusy(false) }
  }
  if (open) return <>
    <App />
    <button className="fixed bottom-2 left-2 z-50 rounded-lg px-3 py-1 text-sm bg-white text-black shadow" onClick={() => { signOut(); setOpen(false) }}>Lock workspace</button>
  </>
  return <main className="min-h-screen grid place-items-center p-6 bg-[var(--mint)]">
    <form className="bg-white text-slate-900 w-full max-w-md rounded-2xl p-7 shadow-md space-y-5" onSubmit={unlock}>
      <h1 className="font-display text-3xl font-semibold">MediAgent</h1>
      <p>Private workspace for one owner. Use fictional details only. The access key stays in memory until you lock or reload.</p>
      <label className="block">Owner access key
        <input className="block w-full mt-2 border rounded-lg p-3" type="password" name="access" autoComplete="off" required />
      </label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className="bg-emerald-900 text-white w-full p-3 rounded-lg" disabled={busy}>{busy ? 'Connecting…' : 'Open workspace'}</button>
    </form>
  </main>
}
createRoot(document.getElementById('root')).render(<StrictMode><OwnerWorkspace /></StrictMode>)
