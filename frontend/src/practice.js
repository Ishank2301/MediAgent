// This adapter never calls the server or stores records outside the page.
let nextId = 1
const appointments = [{
  id: 1, title: 'Example visit', clinic: 'Demo clinic', duration_mins: 30,
  scheduled_at: new Date(Date.now() + 86400000).toISOString(), status: 'upcoming',
}]

export const practiceSchedule = {
  async getAppointments() {
    return appointments.map(item => ({ ...item }))
      .sort((a, b) => Date.parse(a.scheduled_at) - Date.parse(b.scheduled_at))
  },
  async bookAppointment({title, doctor_name, clinic, location, scheduled_at, duration_mins, notes}) {
    appointments.push({id: ++nextId, title, doctor_name, clinic, location, scheduled_at,
      duration_mins, notes, status: 'upcoming'})
  },
  async cancelAppt(id) {
    const item = appointments.find(entry => entry.id === id)
    if (!item) throw Error('Unknown entry')
    item.status = 'cancelled'
  },
}
