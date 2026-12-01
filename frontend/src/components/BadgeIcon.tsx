import { useId } from 'react'

/** Цвет автозначка по сфере мероприятия. */
const SPHERE_COLORS: Record<string, string> = {
  Добровольческое: '#2f9e44',
  Досуговое: '#f08c00',
  Спортивное: '#1c7ed6',
  Творческое: '#ae3ec9',
  Патриотическое: '#c92a2a',
  Профориентационное: '#0c8599',
  Медиа: '#e64980',
  Трудовое: '#5c940d',
}
const FALLBACK = ['#495057', '#364fc7', '#a61e4d', '#087f5b']

export function sphereColor(sphere: string) {
  if (SPHERE_COLORS[sphere]) return SPHERE_COLORS[sphere]
  const hash = [...sphere].reduce((h, c) => h + c.charCodeAt(0), 0)
  return FALLBACK[hash % FALLBACK.length]
}

function initials(title: string) {
  const words = title.replace(/[«»"']/g, '').split(/\s+/).filter((w) => w.length > 2 || /\d/.test(w))
  return (words.length >= 2 ? words[0][0] + words[1][0] : (words[0] ?? title).slice(0, 2)).toUpperCase()
}

/**
 * Значок мероприятия: загруженная картинка в круге или автозначок
 * (цвет сферы, первые буквы названия, год). Можно встраивать в другой SVG через x/y.
 */
export function BadgeIcon({
  title,
  sphere,
  date,
  image,
  size = 56,
  x,
  y,
}: {
  title: string
  sphere: string
  date: string
  image: string | null
  size?: number
  x?: number
  y?: number
}) {
  const clip = useId()
  const color = sphereColor(sphere)
  const year = new Date(date).getFullYear()
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" x={x} y={y} role="img" aria-label={title}>
      <title>{title}</title>
      <defs>
        <clipPath id={clip}>
          <circle cx="50" cy="50" r="44" />
        </clipPath>
      </defs>
      <circle cx="50" cy="50" r="48" fill="#fff" />
      <circle cx="50" cy="50" r="46" fill={color} />
      {image ? (
        <image href={image} x="6" y="6" width="88" height="88" clipPath={`url(#${clip})`} preserveAspectRatio="xMidYMid slice" />
      ) : (
        <>
          <circle cx="50" cy="50" r="36" fill="none" stroke="#fff" strokeOpacity="0.6" strokeWidth="2" strokeDasharray="4 3" />
          <text x="50" y="57" textAnchor="middle" fontSize="28" fontWeight="700" fill="#fff" fontFamily="system-ui, sans-serif">
            {initials(title)}
          </text>
          <text x="50" y="78" textAnchor="middle" fontSize="12" fill="#fff" fillOpacity="0.85" fontFamily="system-ui, sans-serif">
            {year}
          </text>
        </>
      )}
    </svg>
  )
}
