import { useId } from 'react'
import type { Profile } from '../types'
import { BadgeIcon } from './BadgeIcon'
import { Brick, ExPatchShape, PositionPatch, RoundChevron, SemesterPatch } from './insignia'

/**
 * Бойцовка (целинка) по «Положению о символике и атрибутике РСО», рис. 1-2.
 *
 * Спереди (зритель смотрит на бойца, поэтому левая сторона куртки - справа на рисунке):
 * - левый рукав: флаг РФ, шеврон РСО, шеврон регионального отделения;
 * - правый рукав: шеврон Штаба СО КубГАУ и шеврон (эмблема) отряда;
 * - над левым карманом: должностная нашивка (лычки: отряд - 1, Штаб - 2), не больше двух;
 * - под левым карманом: экс-нашивки; на левом кармане: наградные знаки (достижения);
 * - левая сторона воротника: целинные кирпичи снизу вверх;
 * - правая сторона воротника и правый карман: значки участника мероприятий;
 * - под правым карманом: годички-семестровки.
 * Сзади - накатка: название отряда, специализация, эмблема, год, вуз, регион.
 */

/** Затемнить/осветлить цвет #rrggbb. */
function shade(hex: string, amount: number) {
  const n = parseInt(hex.slice(1), 16)
  const ch = (shift: number) => Math.max(0, Math.min(255, ((n >> shift) & 255) + amount))
  return `#${[16, 8, 0].map((s) => ch(s).toString(16).padStart(2, '0')).join('')}`
}

const SPECIALIZATION: Record<string, string> = {
  ssho: 'ССхО', sso: 'ССО', spo: 'СПО', sservo: 'ССервО', sputo: 'СПутО', seo: 'СЭО', sop: 'СОП', smo: 'СМО',
}

// раскладка значков мероприятий: правый карман 3×3, затем правая сторона воротника
const BADGE_SPOTS: [number, number][] = [
  ...[0, 1, 2].flatMap((row) => [0, 1, 2].map((col): [number, number] => [282 + col * 25, 196 + row * 23])),
  [292, 70], [304, 92], [316, 114], [296, 128],
]

type Props = { profile: Profile; side: 'front' | 'back'; width?: number }

export function Jacket({ profile, side, width = 620 }: Props) {
  const id = useId()
  const color = profile.look.jacket_color || '#c8935f'
  const seam = shade(color, -45)
  const light = shade(color, 25)
  const wear = profile.look.wear
  const sleeveEnd = wear === 'rolled' ? 0.78 : 1 // закатанные рукава короче

  return (
    <svg viewBox="0 0 760 430" width={width} style={{ maxWidth: '100%', height: 'auto' }} role="img"
      aria-label={side === 'front' ? 'Бойцовка спереди' : 'Бойцовка сзади, накатка'}>
      <defs>
        <filter id={`${id}-worn`}>
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" result="noise" />
          <feColorMatrix in="noise" type="saturate" values="0" />
          <feComponentTransfer>
            <feFuncA type="table" tableValues="0 0.18" />
          </feComponentTransfer>
          <feComposite in2="SourceGraphic" operator="in" />
        </filter>
      </defs>

      <JacketShape color={color} seam={seam} light={light} sleeveEnd={sleeveEnd} side={side} />
      {wear === 'worn' && (
        <g filter={`url(#${id}-worn)`}>
          <JacketShape color="#fff" seam="#fff" light="#fff" sleeveEnd={sleeveEnd} side={side} plain />
        </g>
      )}

      {side === 'front' ? <Front profile={profile} id={id} /> : <Back profile={profile} id={id} />}
    </svg>
  )
}

function JacketShape({ color, seam, light, sleeveEnd, side, plain = false }: {
  color: string
  seam: string
  light: string
  sleeveEnd: number
  side: 'front' | 'back'
  plain?: boolean
}) {
  // рукава: от плеча к манжете; sleeveEnd укорачивает их
  const lx = 255 - 225 * sleeveEnd
  const rx = 505 + 225 * sleeveEnd
  const ly = 60 + 160 * sleeveEnd
  return (
    <g stroke={plain ? 'none' : seam} strokeWidth="2.5" strokeLinejoin="round">
      <path fill={color} d={`M255,58 L${lx},${ly} L${lx + 22},${ly + 42} L262,180 Z`} />
      <path fill={color} d={`M505,58 L${rx},${ly} L${rx - 22},${ly + 42} L498,180 Z`} />
      {!plain && (
        <>
          <path fill={light} d={`M${lx},${ly} L${lx + 22},${ly + 42} L${lx + 34},${ly + 34} L${lx + 12},${ly - 6} Z`} />
          <path fill={light} d={`M${rx},${ly} L${rx - 22},${ly + 42} L${rx - 34},${ly + 34} L${rx - 12},${ly - 6} Z`} />
        </>
      )}
      <path fill={color} d="M255,58 Q300,36 345,30 L380,52 L415,30 Q460,36 505,58 L498,180 L503,408 L257,408 L262,180 Z" />
      {!plain && side === 'front' && (
        <>
          {/* воротник и планка с пуговицами */}
          <path fill={light} d="M345,30 L330,62 L362,88 L380,52 Z" />
          <path fill={light} d="M415,30 L430,62 L398,88 L380,52 Z" />
          <line x1="380" y1="52" x2="380" y2="408" />
          {[110, 160, 210, 260, 310, 360].map((y) => (
            <circle key={y} cx="390" cy={y} r="4" fill={seam} stroke="none" />
          ))}
          {/* нагрудные карманы с клапанами */}
          <rect x="275" y="188" width="85" height="80" rx="4" fill="none" />
          <path d="M275,188 L360,188 L360,206 L317,214 L275,206 Z" fill={light} />
          <rect x="400" y="188" width="85" height="80" rx="4" fill="none" />
          <path d="M400,188 L485,188 L485,206 L442,214 L400,206 Z" fill={light} />
          <line x1="257" y1="392" x2="503" y2="392" />
        </>
      )}
      {!plain && side === 'back' && (
        <>
          <path d="M262,110 L498,110" />
          <line x1="257" y1="392" x2="503" y2="392" />
        </>
      )}
    </g>
  )
}

function Front({ profile, id }: { profile: Profile; id: string }) {
  const ins = profile.insignia
  const badges = new Map(profile.badges.map((b) => [b.event_id, b]))
  const worn = profile.worn_badge_ids.map((e) => badges.get(e)).filter(Boolean) as Profile['badges']
  const awards = profile.achievements.filter((a) => a.achieved)

  return (
    <g>
      {/* левый рукав (справа на рисунке): флаг РФ, РСО, региональное отделение */}
      <g transform="translate(540,92) rotate(28)">
        <title>Флаг Российской Федерации</title>
        <rect width="34" height="24" fill="#fff" stroke="#1c3f94" strokeWidth="1.5" />
        <rect y="8" width="34" height="8" fill="#1c3f94" />
        <rect y="16" width="34" height="8" fill="#d52b1e" />
      </g>
      <RoundChevron cx={598} cy={146} r={21} image={ins.chevrons.rso?.image ?? null}
        title={ins.chevrons.rso?.title ?? 'РСО'} fill="#3a53a4" clipId={`${id}-rso`} />
      <RoundChevron cx={650} cy={176} r={19} image={ins.chevrons.region?.image ?? null}
        title={ins.chevrons.region?.title ?? 'Регион'} fill="#2b2d6e" clipId={`${id}-reg`} />

      {/* правый рукав (слева на рисунке): Штаб СО КубГАУ и отряд */}
      <RoundChevron cx={208} cy={118} r={21} image={ins.chevrons.hq?.image ?? null}
        title={ins.chevrons.hq?.title ?? 'Штаб'} fill="#c92a2a" clipId={`${id}-hq`} />
      {profile.squad && (
        <RoundChevron cx={155} cy={148} r={19} image={profile.squad.emblem} title={profile.squad.name}
          fill="#7a2e2e" clipId={`${id}-squad`} />
      )}

      {/* над левым карманом: должностные нашивки (верхняя - над нижней) */}
      {ins.position_patches.map((p, i) => (
        <PositionPatch key={i} x={396} y={160 - (ins.position_patches.length - 1 - i) * 28} w={92}
          role={p.role} direction={p.direction} chevrons={p.level === 'hq' ? 2 : 1} label={p.label} />
      ))}

      {/* на левом кармане: наградные знаки (достижения) */}
      {awards.slice(0, 8).map((a, i) => (
        <g key={a.id}>
          <title>{`${a.title}: ${a.description}`}</title>
          <circle cx={414 + (i % 4) * 19} cy={230 + Math.floor(i / 4) * 20} r="8" fill="#ffd43b" stroke="#b8860b" strokeWidth="1" />
          <text x={414 + (i % 4) * 19} y={234 + Math.floor(i / 4) * 20} textAnchor="middle" fontSize="10">
            {a.icon}
          </text>
        </g>
      ))}

      {/* под левым карманом: экс-нашивки */}
      {ins.ex_patches.slice(0, 3).map((e, i) => (
        <ExPatchShape key={e.id} x={412} y={278 + i * 28} kind={e.kind} direction={e.rso_direction}
          label={`${e.kind_display} (${e.level_display}), ${e.year_from}-${e.year_to}`} />
      ))}

      {/* левая сторона воротника: целинные кирпичи, снизу вверх */}
      {ins.bricks.slice(-4).map((year, i) => (
        <Brick key={year} x={420 + i * 4} y={74 - i * 14 + 30} year={year} />
      ))}

      {/* правый карман и воротник: значки мероприятий */}
      {worn.slice(0, BADGE_SPOTS.length).map((b, i) => (
        <BadgeIcon key={b.event_id} title={b.title} sphere={b.sphere_name} date={b.starts_at} image={b.image}
          size={22} x={BADGE_SPOTS[i][0]} y={BADGE_SPOTS[i][1]} />
      ))}

      {/* под правым карманом: годички, снизу - первый год */}
      {ins.semester_patches.slice(-3).map((s, i, arr) => (
        <SemesterPatch key={s.id} x={273} y={300 + (arr.length - 1 - i) * 26} w={90}
          squad={s.squad_name} year={s.year} location={s.location} />
      ))}
    </g>
  )
}

function Back({ profile, id }: { profile: Profile; id: string }) {
  const squad = profile.squad
  const lines = squad
    ? [squad.name.toUpperCase(), SPECIALIZATION[squad.direction] ?? '']
    : ['ШТАБ СО', 'КУБГАУ']
  const year = squad ? (profile.joined_year ?? squad.founded_year) : null
  const emblem = squad?.emblem ?? profile.insignia.chevrons.hq?.image ?? null

  return (
    <g fill="#fff" fontFamily="system-ui, sans-serif" textAnchor="middle">
      <title>Накатка на спине (п. 2.1 Положения)</title>
      <text x="380" y="160" fontSize={lines[0].length > 12 ? 26 : 34} fontWeight="900" letterSpacing="2">
        {lines[0]}
      </text>
      {lines[1] && (
        <text x="380" y="188" fontSize="18" fontWeight="700" letterSpacing="4" fillOpacity="0.9">
          {lines[1]}
        </text>
      )}
      <RoundChevron cx={380} cy={255} r={46} image={emblem} title={squad?.name.slice(0, 2).toUpperCase() ?? 'СО'}
        fill="#7a2e2e" clipId={`${id}-back`} />
      {year && (
        <text x="380" y="328" fontSize="20" fontWeight="800">
          {year}
        </text>
      )}
      <text x="380" y="356" fontSize="13" fontWeight="700" letterSpacing="2">
        КУБГАУ
      </text>
      <text x="380" y="374" fontSize="11" letterSpacing="2" fillOpacity="0.85">
        КРАСНОДАРСКИЙ КРАЙ
      </text>
    </g>
  )
}
