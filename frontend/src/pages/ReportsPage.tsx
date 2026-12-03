import {
  Alert, Anchor, Badge, Button, Checkbox, Group, Paper, Progress, Select, SimpleGrid, Stack,
  Table, Tabs, Text, TextInput, Title,
} from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { CardList, ListCard } from '../components/CardList'
import { ExportFieldsModal } from '../components/ExportFieldsModal'
import { PageSkeleton, ListSkeleton } from '../components/Skeletons'
import { formatDate } from '../format'
import {
  REPORT_STATUS_COLORS, type Dashboard, type Paginated, type ReportRow, type Sphere, type Squad,
} from '../types'

// --- период ---

type Preset = 'month' | 'prev_month' | 'year' | 'all' | 'custom'

const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

function presetRange(preset: Preset): [string, string] {
  const now = new Date()
  const y = now.getFullYear()
  const m = now.getMonth()
  switch (preset) {
    case 'month':
      return [iso(new Date(y, m, 1)), iso(new Date(y, m + 1, 0))]
    case 'prev_month':
      return [iso(new Date(y, m - 1, 1)), iso(new Date(y, m, 0))]
    case 'year': {
      // учебный год: с 1 сентября по 31 августа
      const start = m >= 8 ? y : y - 1
      return [iso(new Date(start, 8, 1)), iso(new Date(start + 1, 7, 31))]
    }
    default:
      return ['', '']
  }
}

const PRESETS = [
  { value: 'month', label: 'Этот месяц' },
  { value: 'prev_month', label: 'Прошлый месяц' },
  { value: 'year', label: 'Учебный год' },
  { value: 'all', label: 'Всё время' },
  { value: 'custom', label: 'Свой период' },
]

const STATES = [
  { value: '', label: 'Все' },
  { value: 'overdue', label: 'Просроченные' },
  { value: 'missing', label: 'Не сдан' },
  { value: 'draft', label: 'Черновик' },
  { value: 'submitted', label: 'На проверке' },
  { value: 'returned', label: 'На доработке' },
  { value: 'accepted', label: 'Принят' },
]

const MONTHS = new Intl.DateTimeFormat('ru-RU', { month: 'long', year: 'numeric' })

export function ReportsPage() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') ?? 'summary'
  const preset = (params.get('period') as Preset) ?? 'year'
  const [customFrom, setCustomFrom] = useState(params.get('from') ?? '')
  const [customTo, setCustomTo] = useState(params.get('to') ?? '')
  const squad = params.get('squad')
  const sphere = params.get('sphere')
  const state = params.get('state') ?? ''
  const isHq = Boolean(user?.permissions.is_hq_staff)

  const setParam = (key: string, value: string | null) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }

  const [from, to] = preset === 'custom' ? [customFrom, customTo] : presetRange(preset)
  const filterQuery = new URLSearchParams()
  if (from) filterQuery.set('from', from)
  if (to) filterQuery.set('to', to)
  if (squad) filterQuery.set('squad', squad)
  if (sphere) filterQuery.set('sphere', sphere)
  const qs = filterQuery.toString()

  const spheres = useQuery({
    queryKey: ['spheres'],
    queryFn: () => api<Sphere[]>('/events/spheres/'),
    staleTime: Infinity,
  })
  const squads = useQuery({
    queryKey: ['squads'],
    queryFn: () => api<Paginated<Squad>>('/org/squads/'),
    enabled: isHq,
  })

  return (
    <>
      <Title order={2} mb="md">
        Отчётность
      </Title>

      <Paper withBorder p="sm" mb="md">
        <Group align="flex-end" gap="sm" className="stack-fields">
          <Select
            label="Период"
            data={PRESETS}
            value={preset}
            onChange={(v) => setParam('period', v)}
            allowDeselect={false}
            w={170}
          />
          {preset === 'custom' && (
            <>
              <TextInput type="date" label="С" value={customFrom} onChange={(e) => setCustomFrom(e.currentTarget.value)} />
              <TextInput type="date" label="По" value={customTo} onChange={(e) => setCustomTo(e.currentTarget.value)} />
            </>
          )}
          {isHq && (
            <Select
              label="Отряд"
              placeholder="Все отряды"
              data={(squads.data?.results ?? []).map((s) => ({ value: String(s.id), label: s.name }))}
              value={squad}
              onChange={(v) => setParam('squad', v)}
              clearable
              w={200}
            />
          )}
          <Select
            label="Сфера"
            placeholder="Все сферы"
            data={(spheres.data ?? []).map((s) => ({ value: String(s.id), label: s.name }))}
            value={sphere}
            onChange={(v) => setParam('sphere', v)}
            clearable
            w={200}
          />
        </Group>
      </Paper>

      <Tabs value={tab} onChange={(v) => setParam('tab', v === 'summary' ? null : v)} mb="md">
        <Tabs.List>
          <Tabs.Tab value="summary">Сводка</Tabs.Tab>
          <Tabs.Tab value="reports">Отчёты</Tabs.Tab>
        </Tabs.List>
      </Tabs>

      {tab === 'summary' ? (
        <DashboardView qs={qs} />
      ) : (
        <ReportsList qs={qs} state={state} onState={(v) => setParam('state', v || null)} />
      )}
    </>
  )
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <Paper withBorder p="md">
      <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
        {label}
      </Text>
      <Text fz={28} fw={700} lh={1.2}>
        {value}
      </Text>
    </Paper>
  )
}

function DashboardView({ qs }: { qs: string }) {
  const query = useQuery({
    queryKey: ['reports', 'dashboard', qs],
    queryFn: () => api<Dashboard>(`/reports/dashboard/?${qs}`),
  })
  if (query.isPending) return <PageSkeleton rows={3} height={90} />
  if (query.error) {
    return <Alert color="red">{query.error instanceof ApiError ? query.error.message : 'Ошибка'}</Alert>
  }
  const d = query.data
  const maxSphere = Math.max(1, ...d.by_sphere.map((s) => s.events))
  const maxSquad = Math.max(1, ...d.by_squad.map((s) => s.attendances))

  return (
    <Stack gap="lg">
      <SimpleGrid cols={{ base: 2, md: 4 }}>
        <Stat label="Мероприятий" value={d.totals.events} />
        <Stat label="Посещений" value={d.totals.attendances} />
        <Stat label="Разных бойцов" value={d.totals.unique_participants} />
        <Stat label="Внешних участников" value={d.totals.external_participants} />
      </SimpleGrid>

      <div>
        <Title order={4} mb="xs">
          Отчёты
        </Title>
        <Group gap="xs">
          <Badge color="green" variant="light" size="lg">принято: {d.reports.accepted}</Badge>
          <Badge color="yellow" variant="light" size="lg">на проверке: {d.reports.submitted}</Badge>
          <Badge color="orange" variant="light" size="lg">на доработке: {d.reports.returned}</Badge>
          <Badge color="gray" variant="light" size="lg">не сдано: {d.reports.missing + d.reports.draft}</Badge>
        </Group>
        {d.overdue.length > 0 && (
          <Alert color="red" title={`Просрочено: ${d.overdue.length}`} mt="sm">
            <Stack gap={2}>
              {d.overdue.map((o) => (
                <Anchor key={o.event_id} component={Link} to={`/events/${o.event_id}`} size="sm" className="tap-link">
                  {o.title} · {o.organizer_name} · {formatDate(o.starts_at)}
                </Anchor>
              ))}
            </Stack>
          </Alert>
        )}
      </div>

      <SimpleGrid cols={{ base: 1, md: 2 }}>
        <div>
          <Title order={4} mb="xs">
            По сферам
          </Title>
          {d.by_sphere.length === 0 && <Text c="dimmed">Нет данных</Text>}
          <Stack gap={8}>
            {d.by_sphere.map((s) => (
              <div key={s.sphere}>
                <Group justify="space-between" gap="xs">
                  <Text size="sm">{s.sphere}</Text>
                  <Text size="sm" c="dimmed">
                    {s.events} мер. · {s.attendances} посещ.
                  </Text>
                </Group>
                <Progress value={(s.events / maxSphere) * 100} size="sm" />
              </div>
            ))}
          </Stack>
        </div>
        <div>
          <Title order={4} mb="xs">
            По месяцам
          </Title>
          {d.by_month.length === 0 && <Text c="dimmed">Нет данных</Text>}
          {d.by_month.length > 0 && (
            <Table verticalSpacing={4}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Месяц</Table.Th>
                  <Table.Th ta="right">Мероприятий</Table.Th>
                  <Table.Th ta="right">Посещений</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {d.by_month.map((m) => (
                  <Table.Tr key={m.month}>
                    <Table.Td>{MONTHS.format(new Date(m.month))}</Table.Td>
                    <Table.Td ta="right">{m.events}</Table.Td>
                    <Table.Td ta="right">{m.attendances}</Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          )}
        </div>
      </SimpleGrid>

      <div>
        <Title order={4} mb="xs">
          По отрядам
        </Title>
        <CardList>
          {d.by_squad.map((s) => (
            <ListCard key={s.squad_id}>
              <Anchor component={Link} to={`/squads/${s.squad_id}`} fw={600} className="tap-link">
                {s.squad}
              </Anchor>
              <Text size="sm" c="dimmed">
                Бойцов: {s.members} · активных: {s.active_members}
                {s.members > 0 ? ` (${Math.round((s.active_members / s.members) * 100)}%)` : ''} · организовал:{' '}
                {s.organized_events}
              </Text>
              <Group gap="xs" wrap="nowrap" mt={4}>
                <Progress value={(s.attendances / maxSquad) * 100} size="sm" style={{ flex: 1 }} />
                <Text size="sm">{s.attendances}</Text>
              </Group>
            </ListCard>
          ))}
        </CardList>
        <Table.ScrollContainer minWidth={560} visibleFrom="sm">
          <Table striped verticalSpacing={6}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Отряд</Table.Th>
                <Table.Th ta="right">Бойцов</Table.Th>
                <Table.Th ta="right">Активных</Table.Th>
                <Table.Th ta="right">Организовал</Table.Th>
                <Table.Th w="30%">Посещений</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {d.by_squad.map((s) => (
                <Table.Tr key={s.squad_id}>
                  <Table.Td>
                    <Anchor component={Link} to={`/squads/${s.squad_id}`} size="sm">
                      {s.squad}
                    </Anchor>
                  </Table.Td>
                  <Table.Td ta="right">{s.members}</Table.Td>
                  <Table.Td ta="right">
                    {s.active_members}
                    {s.members > 0 && (
                      <Text span size="xs" c="dimmed">
                        {' '}
                        ({Math.round((s.active_members / s.members) * 100)}%)
                      </Text>
                    )}
                  </Table.Td>
                  <Table.Td ta="right">{s.organized_events}</Table.Td>
                  <Table.Td>
                    <Group gap="xs" wrap="nowrap">
                      <Progress value={(s.attendances / maxSquad) * 100} size="sm" style={{ flex: 1 }} />
                      <Text size="sm" w={32} ta="right">
                        {s.attendances}
                      </Text>
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
        <Text size="xs" c="dimmed" mt={4}>
          Активные - бойцы, побывавшие хотя бы на одном мероприятии за период.
        </Text>
      </div>
    </Stack>
  )
}

function ReportsList({ qs, state, onState }: { qs: string; state: string; onState: (v: string) => void }) {
  const [selected, setSelected] = useState<number[]>([])
  // адрес выгрузки; null - окно выбора столбцов закрыто
  const [exportPath, setExportPath] = useState<string | null>(null)
  const query = useQuery({
    queryKey: ['reports', 'list', qs, state],
    queryFn: () => api<ReportRow[]>(`/reports/?${qs}${state ? `&state=${state}` : ''}`),
  })
  const openExport = (ids: number[] | null) =>
    setExportPath(`/reports/export/?${qs}${ids ? `&events=${ids.join(',')}` : ''}`)

  const rows = query.data ?? []
  const allSelected = rows.length > 0 && rows.every((r) => selected.includes(r.event_id))

  return (
    <>
      <Group justify="space-between" mb="sm" align="flex-end">
        <Select label="Статус отчёта" data={STATES} value={state} onChange={(v) => onState(v ?? '')} allowDeselect={false} w={200} />
        <Group gap="xs">
          <Button variant="light" disabled={selected.length === 0} onClick={() => openExport(selected)}>
            Выгрузить выбранные{selected.length ? ` (${selected.length})` : ''}
          </Button>
          <Button onClick={() => openExport(null)}>Сводная по фильтру</Button>
        </Group>
      </Group>
      <ExportFieldsModal
        kind="summary"
        path={exportPath}
        filename="svodka.xlsx"
        opened={exportPath !== null}
        onClose={() => setExportPath(null)}
      />
      {query.isPending && <ListSkeleton rows={4} height={72} />}
      {query.error && (
        <Alert color="red">{query.error instanceof ApiError ? query.error.message : 'Ошибка'}</Alert>
      )}
      {query.data && rows.length === 0 && <Text c="dimmed">Нет проведённых мероприятий по этим условиям.</Text>}
      {rows.length > 0 && (
        <CardList>
          {rows.map((r) => (
            <ListCard key={r.event_id}>
              <Group wrap="nowrap" align="flex-start" gap="xs">
                <Checkbox
                  mt={2}
                  aria-label={`Выбрать: ${r.title}`}
                  checked={selected.includes(r.event_id)}
                  onChange={(e) => {
                    const checked = e.currentTarget.checked
                    setSelected((s) => (checked ? [...s, r.event_id] : s.filter((x) => x !== r.event_id)))
                  }}
                />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <Anchor component={Link} to={`/events/${r.event_id}`} fw={600} className="tap-link">
                    {r.title}
                  </Anchor>
                  <Text size="sm" c="dimmed">
                    {formatDate(r.starts_at)} · {r.sphere_name}
                  </Text>
                  <Text size="sm" c="dimmed">
                    {r.organizer_name} · были: {r.attended_count}
                  </Text>
                  <Group gap={4} mt={4}>
                    <Badge color={REPORT_STATUS_COLORS[r.report.status]} variant="light">
                      {r.report.status_display}
                    </Badge>
                    {r.report.overdue && <Badge color="red">просрочен</Badge>}
                  </Group>
                </div>
              </Group>
            </ListCard>
          ))}
          <Checkbox
            label="Выбрать все"
            checked={allSelected}
            indeterminate={selected.length > 0 && !allSelected}
            onChange={() => setSelected(allSelected ? [] : rows.map((r) => r.event_id))}
          />
        </CardList>
      )}
      {rows.length > 0 && (
        <Table.ScrollContainer minWidth={640} visibleFrom="sm">
          <Table striped highlightOnHover verticalSpacing={6}>
            <Table.Thead>
              <Table.Tr>
                <Table.Th w={36}>
                  <Checkbox
                    aria-label="Выбрать все"
                    checked={allSelected}
                    indeterminate={selected.length > 0 && !allSelected}
                    onChange={() => setSelected(allSelected ? [] : rows.map((r) => r.event_id))}
                  />
                </Table.Th>
                <Table.Th>Дата</Table.Th>
                <Table.Th>Мероприятие</Table.Th>
                <Table.Th>Организатор</Table.Th>
                <Table.Th ta="right">Были</Table.Th>
                <Table.Th>Отчёт</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {rows.map((r) => (
                <Table.Tr key={r.event_id}>
                  <Table.Td>
                    <Checkbox
                      aria-label={`Выбрать: ${r.title}`}
                      checked={selected.includes(r.event_id)}
                      onChange={(e) => {
                        const checked = e.currentTarget.checked
                        setSelected((s) => (checked ? [...s, r.event_id] : s.filter((x) => x !== r.event_id)))
                      }}
                    />
                  </Table.Td>
                  <Table.Td>{formatDate(r.starts_at)}</Table.Td>
                  <Table.Td>
                    <Anchor component={Link} to={`/events/${r.event_id}`} size="sm">
                      {r.title}
                    </Anchor>
                    <Text size="xs" c="dimmed">
                      {r.sphere_name}
                    </Text>
                  </Table.Td>
                  <Table.Td>{r.organizer_name}</Table.Td>
                  <Table.Td ta="right">{r.attended_count}</Table.Td>
                  <Table.Td>
                    <Group gap={4}>
                      <Badge color={REPORT_STATUS_COLORS[r.report.status]} variant="light">
                        {r.report.status_display}
                      </Badge>
                      {r.report.overdue && <Badge color="red">просрочен</Badge>}
                    </Group>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}
    </>
  )
}
