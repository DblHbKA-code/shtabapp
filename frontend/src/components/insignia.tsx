/**
 * Знаки отличия по «Положению о символике и атрибутике РСО» (рис. 4, 7):
 * должностная нашивка, экс-нашивка, целинный кирпич, годичка, шеврон.
 * Всё рисуется как <g> внутри SVG куртки, координаты - левый верхний угол.
 */

const YELLOW = '#ffe500'
const RED = '#d71920'

/** Пиктограммы 20×20: должности (рис. 4) и направления отрядов. */
export function InsigniaIcon({ kind, x, y, size = 20, color = RED }: {
  kind: string
  x: number
  y: number
  size?: number
  color?: string
}) {
  const s = size / 20
  const t = `translate(${x},${y}) scale(${s})`
  switch (kind) {
    case 'commander': // звезда
      return <polygon transform={t} fill={color}
        points="10,1 12.4,7.4 19,7.6 13.8,11.8 15.6,18.4 10,14.6 4.4,18.4 6.2,11.8 1,7.6 7.6,7.4" />
    case 'commissar': // факел
      return (
        <g transform={t} fill={color}>
          <path d="M10 1 C14 5 15 8 12 11 C13 8 11 7 10 6 C9 8 7 9 8 11 C5 9 6 5 10 1Z" />
          <polygon points="7,12 13,12 10,19" />
        </g>
      )
    case 'methodist':
    case 'staff': // молоток и мастерок
      return (
        <g transform={t} stroke={color} strokeWidth="2.4" strokeLinecap="round" fill={color}>
          <line x1="4" y1="17" x2="14" y2="5" />
          <rect x="11" y="2" width="7" height="5" transform="rotate(40 14.5 4.5)" stroke="none" />
          <line x1="16" y1="17" x2="7" y2="8" />
        </g>
      )
    case 'press_head': // солнце с лучами
      return (
        <g transform={t} stroke={color} strokeWidth="1.6" fill="none">
          <path d="M3 3 A5 5 0 0 1 8 8" strokeWidth="2.6" />
          {[0, 15, 30, 45, 60, 75].map((a) => {
            const r = (a * Math.PI) / 180
            return <line key={a} x1={3 + 7 * Math.cos(r)} y1={3 + 7 * Math.sin(r)} x2={3 + 16 * Math.cos(r)} y2={3 + 16 * Math.sin(r)} />
          })}
        </g>
      )
    case 'ssho': // колос
      return (
        <g transform={t} fill={color}>
          <rect x="9.2" y="3" width="1.6" height="16" />
          {[4, 7.5, 11].map((yy) => (
            <g key={yy}>
              <ellipse cx="7" cy={yy + 1.5} rx="2" ry="3" transform={`rotate(-30 7 ${yy + 1.5})`} />
              <ellipse cx="13" cy={yy + 1.5} rx="2" ry="3" transform={`rotate(30 13 ${yy + 1.5})`} />
            </g>
          ))}
        </g>
      )
    case 'sputo': // рыба
      return (
        <g transform={t} fill={color}>
          <ellipse cx="9" cy="10" rx="7" ry="4" />
          <polygon points="15,10 20,5 20,15" />
          <circle cx="5" cy="9" r="1" fill={YELLOW} />
        </g>
      )
    case 'sservo': // большой палец вверх
      return (
        <g transform={t} fill={color}>
          <rect x="2" y="9" width="4" height="9" rx="1" />
          <path d="M7 9 L10 2 C12 2 12.5 4 12 6 L11.5 8 L17 8 C18.5 8 19 9.5 18.5 11 L16.5 17 C16 18 15 18 14 18 L7 18Z" />
        </g>
      )
    case 'spo': // пионерский галстук
      return (
        <g transform={t} fill={color}>
          <circle cx="10" cy="6" r="3" />
          <polygon points="8,8 3,18 7,17 10,10" />
          <polygon points="12,8 17,18 13,17 10,10" />
        </g>
      )
    case 'seo': // молния
      return <polygon transform={t} fill={color} points="12,1 4,12 9,12 7,19 16,7 11,7" />
    case 'sop': // вагон
      return (
        <g transform={t} fill={color}>
          <rect x="2" y="5" width="16" height="10" rx="2" />
          <circle cx="6" cy="17" r="2" />
          <circle cx="14" cy="17" r="2" />
          <rect x="4" y="7" width="4" height="3" fill={YELLOW} />
          <rect x="12" y="7" width="4" height="3" fill={YELLOW} />
        </g>
      )
    case 'smo': // крест
      return <path transform={t} fill={color} d="M7 2h6v5h5v6h-5v5H7v-5H2V7h5z" />
    default: // ССО и прочие: каска строителя
      return (
        <g transform={t} fill={color}>
          <path d="M3 14 C3 7 6 4 10 4 C14 4 17 7 17 14Z" />
          <rect x="1" y="14" width="18" height="3" rx="1" />
        </g>
      )
  }
}

/** Должностная нашивка 120×32 мм (рис. 4): пиктограмма + лычки, у бойцов - «ЛСО». */
export function PositionPatch({ x, y, role, direction, chevrons, w = 96, label }: {
  x: number
  y: number
  role: string
  direction: string | null
  chevrons: number
  w?: number
  label?: string
}) {
  const h = w * (32 / 120)
  const sq = h
  const isFighter = role === 'fighter'
  // боец и руководитель направления носят пиктограмму направления, остальные - должности
  const icon = isFighter || role === 'direction_head' ? (direction ?? 'sso') : role
  return (
    <g>
      <title>{label ?? (isFighter ? 'Нашивка бойца ЛСО' : `Должностная нашивка, лычек: ${chevrons}`)}</title>
      <rect x={x} y={y} width={w} height={h} fill={YELLOW} stroke="#c9a400" strokeWidth="0.8" />
      <rect x={x + sq} y={y + 1.5} width={w - sq - 1.5} height={h - 3} fill={RED} />
      <InsigniaIcon kind={icon} x={x + 2.5} y={y + 2.5} size={sq - 5} />
      {isFighter ? (
        <text x={x + sq + (w - sq) / 2} y={y + h * 0.78} textAnchor="middle" fill={YELLOW}
          fontSize={h * 0.72} fontWeight="900" fontFamily="system-ui, sans-serif">
          ЛСО
        </text>
      ) : (
        Array.from({ length: chevrons }, (_, i) => {
          // лычки «<» справа налево, как на рис. 4
          const cx = x + w - 10 - i * (h * 0.62)
          return (
            <path key={i} d={`M${cx} ${y + 3} L${cx - h * 0.42} ${y + h / 2} L${cx} ${y + h - 3}`}
              stroke={YELLOW} strokeWidth={h * 0.2} fill="none" />
          )
        })
      )}
    </g>
  )
}

/** Экс-нашивка (рис. 7): квадрат с пиктограммой и V-образная полоса. */
export function ExPatchShape({ x, y, kind, label, direction }: {
  x: number
  y: number
  kind: string
  label: string
  direction?: string
}) {
  // у экс-руководителя направления - пиктограмма направления
  const icon = kind === 'press' ? 'press_head' : kind === 'direction_head' ? direction || 'sso' : kind
  return (
    <g>
      <title>{label}</title>
      <rect x={x} y={y} width="14" height="14" fill={YELLOW} />
      <InsigniaIcon kind={icon} x={x + 1.5} y={y + 1.5} size={11} />
      <polygon fill={YELLOW} points={`${x + 14},${y} ${x + 37},${y + 9} ${x + 60},${y} ${x + 60},${y + 14} ${x + 37},${y + 23} ${x + 14},${y + 14}`} />
      <polygon fill={RED} points={`${x + 15.5},${y + 2} ${x + 37},${y + 10.5} ${x + 58.5},${y + 2} ${x + 58.5},${y + 12.5} ${x + 37},${y + 21} ${x + 15.5},${y + 12.5}`} />
    </g>
  )
}

/** Целинный кирпич (значок за год), п. 2.4.1. */
export function Brick({ x, y, year }: { x: number; y: number; year: number }) {
  return (
    <g>
      <title>{`Целинный кирпич ${year}`}</title>
      <rect x={x} y={y} width="22" height="11" rx="1.5" fill="#b03a2e" stroke="#ffd43b" strokeWidth="1" />
      <text x={x + 11} y={y + 8.3} textAnchor="middle" fill="#ffd43b" fontSize="7" fontWeight="700"
        fontFamily="system-ui, sans-serif">
        {String(year).slice(-2)}
      </text>
    </g>
  )
}

/** Годичка-семестровка 120×32 мм: отряд, год, место (п. 2.3.6). */
export function SemesterPatch({ x, y, w, squad, year, location }: {
  x: number
  y: number
  w: number
  squad: string
  year: number
  location: string
}) {
  const h = w * (32 / 120)
  return (
    <g>
      <title>{`Годичка: ${squad}, ${year}, ${location}`}</title>
      <rect x={x} y={y} width={w} height={h} rx="1.5" fill="#1d3557" stroke="#f1faee" strokeWidth="0.8" />
      <text x={x + w / 2} y={y + h * 0.48} textAnchor="middle" fill="#f1faee" fontSize={h * 0.36} fontWeight="800"
        fontFamily="system-ui, sans-serif">
        {`${squad.toUpperCase().slice(0, 12)} ${year}`}
      </text>
      <text x={x + w / 2} y={y + h * 0.85} textAnchor="middle" fill="#a8dadc" fontSize={h * 0.26}
        fontFamily="system-ui, sans-serif">
        {location.slice(0, 22)}
      </text>
    </g>
  )
}

/** Круглый шеврон Ø80 мм: загруженная картинка или аккуратная заглушка с подписью. */
export function RoundChevron({ cx, cy, r, image, title, fill, clipId }: {
  cx: number
  cy: number
  r: number
  image: string | null
  title: string
  fill: string
  clipId: string
}) {
  return (
    <g>
      <title>{title}</title>
      <circle cx={cx} cy={cy} r={r + 1.5} fill="#fff" />
      {image ? (
        <>
          <clipPath id={clipId}>
            <circle cx={cx} cy={cy} r={r} />
          </clipPath>
          <image href={image} x={cx - r} y={cy - r} width={r * 2} height={r * 2} clipPath={`url(#${clipId})`}
            preserveAspectRatio="xMidYMid slice" />
        </>
      ) : (
        <>
          <circle cx={cx} cy={cy} r={r} fill={fill} />
          <circle cx={cx} cy={cy} r={r - 3} fill="none" stroke="#fff" strokeOpacity="0.6" strokeWidth="0.8" />
          {/* подпись в две строки и с размером по длине, чтобы не вылезала за круг */}
          {(() => {
            const words = title.split(' ')
            const lines = words.length > 1 && title.length > 7
              ? [words.slice(0, Math.ceil(words.length / 2)).join(' '), words.slice(Math.ceil(words.length / 2)).join(' ')]
              : [title]
            const longest = Math.max(...lines.map((l) => l.length))
            const size = Math.min(r * 0.55, (1.6 * r) / (longest * 0.62))
            return lines.map((line, i) => (
              <text key={i} x={cx} y={cy + size * 0.35 + (i - (lines.length - 1) / 2) * size * 1.1}
                textAnchor="middle" fill="#fff" fontSize={size} fontWeight="800" fontFamily="system-ui, sans-serif">
                {line}
              </text>
            ))
          })()}
        </>
      )}
    </g>
  )
}
