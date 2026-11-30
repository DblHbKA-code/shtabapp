export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export type Direction = 'ssho' | 'sso' | 'spo' | 'sservo' | 'sputo' | 'seo' | 'sop' | 'smo' | 'other'

export const DIRECTIONS: { value: Direction; label: string }[] = [
  { value: 'ssho', label: 'ССхО — сельскохозяйственный' },
  { value: 'sso', label: 'ССО — строительный' },
  { value: 'spo', label: 'СПО — педагогический' },
  { value: 'sservo', label: 'ССервО — сервисный' },
  { value: 'sputo', label: 'СПутО — путинный' },
  { value: 'seo', label: 'СЭО — энергетический' },
  { value: 'sop', label: 'СОП — проводников' },
  { value: 'smo', label: 'СМО — медицинский' },
  { value: 'other', label: 'Другое' },
]

export interface Squad {
  id: number
  name: string
  direction: Direction
  direction_display: string
  emblem: string | null
  founded_year: number | null
  description: string
  is_active: boolean
  members_count: number
  commander: string | null
}

export type Position = 'commander' | 'commissar' | 'methodist' | 'press_head' | 'fighter' | 'candidate'

export const POSITIONS: { value: Position; label: string; command: boolean }[] = [
  { value: 'commander', label: 'Командир', command: true },
  { value: 'commissar', label: 'Комиссар', command: true },
  { value: 'methodist', label: 'Методист', command: true },
  { value: 'press_head', label: 'Руководитель пресс-службы', command: true },
  { value: 'fighter', label: 'Боец', command: false },
  { value: 'candidate', label: 'Кандидат', command: false },
]

export interface Member {
  id: number // id членства
  user_id: number
  full_name: string
  position: Position
  position_display: string
  joined_at: string
  // только для командного состава и Штаба:
  username?: string
  phone?: string
  faculty?: string
  course?: number | null
  must_change_password?: boolean
}

export type HQRole = 'commander' | 'commissar' | 'methodist' | 'press_head' | 'direction_head' | 'specialist'

export const HQ_ROLES: { value: HQRole; label: string }[] = [
  { value: 'commander', label: 'Командир Штаба' },
  { value: 'commissar', label: 'Комиссар Штаба' },
  { value: 'methodist', label: 'Методист Штаба' },
  { value: 'press_head', label: 'Руководитель пресс-службы Штаба' },
  { value: 'direction_head', label: 'Руководитель направления' },
  { value: 'specialist', label: 'Специалист Штаба' },
]

export interface HQPosition {
  id: number
  user: number
  user_full_name: string
  role: HQRole
  role_display: string
  direction: string
  started_at: string
}

export interface UserBrief {
  id: number
  username: string
  full_name: string
  squad: string | null
  must_change_password: boolean
}

export interface Credentials {
  full_name: string
  username: string
  password: string
}
