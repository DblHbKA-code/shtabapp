export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export type Direction = 'ssho' | 'sso' | 'spo' | 'sservo' | 'sputo' | 'seo' | 'sop' | 'smo' | 'other'

export const DIRECTIONS: { value: Direction; label: string }[] = [
  { value: 'ssho', label: 'ССхО - сельскохозяйственный' },
  { value: 'sso', label: 'ССО - строительный' },
  { value: 'spo', label: 'СПО - педагогический' },
  { value: 'sservo', label: 'ССервО - сервисный' },
  { value: 'sputo', label: 'СПутО - путинный' },
  { value: 'seo', label: 'СЭО - энергетический' },
  { value: 'sop', label: 'СОП - проводников' },
  { value: 'smo', label: 'СМО - медицинский' },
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
  last_name?: string
  first_name?: string
  middle_name?: string
  phone?: string
  faculty?: string
  course?: number | null
  study_group?: string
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
  rso_direction: '' | 'ssho' | 'seo'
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
  report: ReportSummary | null
  points_participant: number
  points_organizer: number
  points_winner: number
  badge: string | null
}

// --- Геймификация ---

export interface EarnedBadge {
  event_id: number
  title: string
  starts_at: string
  sphere_name: string
  image: string | null
  role: ParticipationRole
  role_display: string
}

export interface Look {
  jacket_color: string
  wear: 'new' | 'worn' | 'rolled' | string
  nick_color: string | null
  prefix: string | null
  suffix: string | null
  title: string | null
  background: string
  frame: string
}

export type NickStyle = Pick<Look, 'prefix' | 'suffix' | 'nick_color' | 'title'>

export interface Chevron {
  title: string
  image: string | null
}

export interface Profile {
  user: { id: number; full_name: string; first_name: string; last_name: string; study_group: string }
  squad: {
    id: number
    name: string
    direction: Direction
    direction_display: string
    emblem: string | null
    founded_year: number | null
  } | null
  position: { value: Position; display: string } | null
  joined_year: number | null
  hq_positions: { role: HQRole; role_display: string; direction: string }[]
  season: string
  points: { season: number; all_time: number; balance: number | null }
  rank: { place: number; of: number } | null
  level: { name: string; min_points: number; next_name: string | null; next_min_points: number | null }
  look: Look
  insignia: {
    position_patches: { level: 'squad' | 'hq'; role: string; direction: Direction | null; label: string }[]
    ex_patches: ExPatch[]
    bricks: number[]
    semester_patches: { id: number; squad_name: string; year: number; location: string; employer: string; project: string }[]
    chevrons: Partial<Record<'rso' | 'region' | 'hq', Chevron>>
  }
  badges: EarnedBadge[]
  worn_badge_ids: number[]
  ex_candidates:
    | { kind: string; level: string; where: string; rso_direction?: string; year_from: number; year_to: number }[]
    | null
  achievements: {
    id: number
    title: string
    description: string
    icon: string
    achieved: boolean
    progress: number
    threshold: number
    bonus_points: number
  }[]
  adjustments: { amount: number; comment: string; created_at: string }[] | null
  can_adjust: boolean
}

export interface ExPatch {
  id: number
  user: number
  kind: string
  kind_display: string
  level: string
  level_display: string
  rso_direction: string
  year_from: number
  year_to: number
}

export interface FighterRow {
  rank: number
  user_id: number
  full_name: string
  squad_id: number
  squad_name: string
  position_display: string
  points: number
  attended: number
  nick: NickStyle
}

export interface CosmeticItem {
  id: number
  kind: string
  kind_display: string
  name: string
  value: string
  price: number
  min_level_points: number
  admin_only: boolean
  owned: boolean
  equipped: boolean
  available: boolean
}

export interface PersonalizationState {
  balance: number
  catalog: CosmeticItem[]
  look: Look
  badge_slots: number
  worn_badge_ids: number[]
}

export interface LaborSemester {
  id: number
  squad: number
  squad_name: string
  year: number
  location: string
  employer: string
  project: string
  participants: number[]
  participant_names: Record<string, string>
}

export interface SquadRow {
  rank: number
  squad_id: number
  name: string
  direction_display: string
  emblem: string | null
  points: number
  members: number
  per_member: number
}

// --- Отчётность ---

export type ReportStatus = 'missing' | 'draft' | 'submitted' | 'returned' | 'accepted'

export const REPORT_STATUS_COLORS: Record<ReportStatus, string> = {
  missing: 'gray',
  draft: 'gray',
  submitted: 'yellow',
  returned: 'orange',
  accepted: 'green',
}

export interface ReportSummary {
  status: ReportStatus
  status_display: string
  deadline: string
  overdue: boolean
}

export interface ReportDetail {
  event: {
    id: number
    title: string
    starts_at: string
    ends_at: string
    location: string
    sphere_name: string
    organizer_name: string
  }
  exists: boolean
  description: string
  links: string[]
  external_participants: number
  participants: { id: number; full_name: string; squad_name: string | null; role_display: string }[]
  participants_count: number
  total_participants: number
  status: ReportStatus
  status_display: string
  review_comment: string
  reviewed_by_name: string | null
  submitted_by_name: string | null
  submitted_at: string | null
  deadline: string
  overdue: boolean
  permissions: { can_edit: boolean; can_submit: boolean; can_accept: boolean; can_return: boolean }
}

export interface ReportRow {
  event_id: number
  title: string
  starts_at: string
  ends_at: string
  location: string
  sphere_name: string
  organizer_name: string
  attended_count: number
  report: ReportSummary
}

export interface Dashboard {
  totals: { events: number; attendances: number; unique_participants: number; external_participants: number }
  reports: Record<ReportStatus, number>
  overdue: { event_id: number; title: string; starts_at: string; organizer_name: string }[]
  by_sphere: { sphere: string; events: number; attendances: number }[]
  by_month: { month: string; events: number; attendances: number }[]
  by_squad: {
    squad_id: number
    squad: string
    direction: string
    members: number
    active_members: number
    attendances: number
    organized_events: number
  }[]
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
