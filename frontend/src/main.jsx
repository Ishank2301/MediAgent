import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App, { AppointmentsPanel } from './App.jsx'
import { practiceSchedule } from './practice.js'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {import.meta.env.MODE === 'demo' ? (
      <main className="mx-auto max-w-3xl pb-12">
        <div className="p-6 pb-0">
          <div className="text-sm font-semibold text-[var(--forest)]">MediAgent · Browser demo</div>
          <h1 className="font-display text-3xl font-bold my-3">Appointment planner</h1>
          <p className="p-4 rounded-xl text-sm bg-[var(--mint)]">
            Try a fictional schedule. Entries disappear on refresh. This demo does not book visits,
            send messages or connect to the medical assistant.
          </p>
        </div>
        <AppointmentsPanel demo service={practiceSchedule} />
      </main>
    ) : <App />}
  </StrictMode>
)

