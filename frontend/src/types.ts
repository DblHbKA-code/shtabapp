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

// --- Мероприятия ---

export interface Sphere {
  id: number
  name: string
}

export type EventStatus = 'draft' | 'pending' | 'published' | 'rejected' | 'cancelled'
export type RegistrationMode = 'command' | 'self' | 'both'

export const REGISTRATION_MODES: { value: RegistrationMode; label: string }[] = [
  { value: 'both', label: 'Бойцы сами и командный состав' },
  { value: 'self', label: 'Бойцы записываются сами' },
  { value: 'command', label: 'Только командный состав заявляет' },
]

export const EVENT_STATUS_COLORS: Record<EventStatus, string> = {
  draft: 'gray',
  pending: 'yellow',
  published: 'green',
  rejected: 'red',
  cancelled: 'dark',
}

export interface EventPermissions {
  can_edit: boolean
  can_review: boolean
  can_manage_tasks: boolean
  self_registration_error: string | null
  registrable_squad_ids: number[]
  can_mark_attendance: boolean
}

export interface ShtabEvent {
  id: number
  title: string
  description: string
  sphere: number
  sphere_name: string
  location: string
  starts_at: string
  ends_at: string
  organizer_squad: number | null
  organizer_name: string
  created_by_name: string
  status: EventStatus
  status_display: string
  review_comment: string
  capacity: number | null
  registration_mode: RegistrationMode
  registration_mode_display: string
  open_to_all_squads: boolean
  participants_count: number
  attended_count: number
  has_started: boolean
  has_ended: boolean
  my_participation: { id: number; role: ParticipationRole; attended: boolean } | null
  permissions: EventPermissions | null
}

export type ParticipationRole = 'participant' | 'organizer' | 'winner'

export const PARTICIPATION_ROLES: { value: ParticipationRole; label: string }[] = [
  { value: 'participant', label: 'Участник' },
  { value: 'organizer', label: 'Организатор' },
  { value: 'winner', label: 'Победитель / призёр' },
]

export interface Participation {
  id: number
  user_id: number
  full_name: string
  squad: number | null
  squad_name: string | null
  role: ParticipationRole
  role_display: string
  attended: boolean
}

export type TaskStatus = 'todo' | 'in_progress' | 'done'

export const TASK_STATUSES: { value: TaskStatus; label: string }[] = [
  { value: 'todo', label: 'К выполнению' },
  { value: 'in_progress', label: 'В работе' },
  { value: 'done', label: 'Готово' },
]

export interface EventTask {
  id: number
  event: number
  event_title: string
  event_starts_at: string
  title: string
  assignee: number | null
  assignee_name: string | null
  due_date: string | null
  status: TaskStatus
  status_display: string
}

export interface Credentials {
  full_name: string
  username: string
  password: string
}
