// Форматирование дат по-русски и преобразования для <input type="datetime-local">

const dateTime = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  hour: '2-digit',
  minute: '2-digit',
})
const time = new Intl.DateTimeFormat('ru-RU', { hour: '2-digit', minute: '2-digit' })
const date = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })
const weekday = new Intl.DateTimeFormat('ru-RU', { weekday: 'short' })

export function formatDateTime(iso: string) {
  return dateTime.format(new Date(iso))
}

export function formatDate(iso: string) {
  return date.format(new Date(iso))
}

/** «12 декабря, 18:00–21:00» или «12 декабря, 18:00 — 14 декабря, 12:00». */
export function formatRange(startIso: string, endIso: string) {
  const start = new Date(startIso)
  const end = new Date(endIso)
  if (start.toDateString() === end.toDateString()) {
    return `${weekday.format(start)}, ${dateTime.format(start)}–${time.format(end)}`
  }
  return `${dateTime.format(start)} — ${dateTime.format(end)}`
}

/** ISO → значение для datetime-local в часовом поясе браузера. */
export function toLocalInput(iso: string) {
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/** Значение datetime-local → ISO с часовым поясом. */
export function fromLocalInput(value: string) {
  return new Date(value).toISOString()
}
