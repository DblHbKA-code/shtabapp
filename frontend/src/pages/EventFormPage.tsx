import {
  Alert, Anchor, Button, Checkbox, Group, NumberInput, Paper, Select, SimpleGrid, Stack,
  Text, Textarea, TextInput, Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { BottomBar } from '../components/BottomBar'
import { PageSkeleton } from '../components/Skeletons'
import { fromLocalInput, toLocalInput } from '../format'
import {
  REGISTRATION_MODES, type Paginated, type RegistrationMode, type ShtabEvent, type Sphere, type Squad,
} from '../types'

export function EventFormPage() {
  const { id } = useParams()
  const editing = id !== undefined
  const event = useQuery({
    queryKey: ['event', Number(id)],
    queryFn: () => api<ShtabEvent>(`/events/${id}/`),
    enabled: editing,
  })

  if (editing && event.isPending) return <PageSkeleton rows={3} height={120} />
  if (editing && event.error) return <Alert color="red">Мероприятие не найдено</Alert>
  // key: форма инициализируется заново, когда данные загрузились
  return <EventForm key={event.data?.id ?? 'new'} event={event.data ?? null} />
}

/** Ошибки DRF по полям: {field: ['текст']} → {field: 'текст'}. */
function fieldErrors(err: unknown): Record<string, string> {
  if (!(err instanceof ApiError) || !err.data || typeof err.data !== 'object') return {}
  return Object.fromEntries(
    Object.entries(err.data as Record<string, unknown>)
      .filter(([, v]) => Array.isArray(v))
      .map(([k, v]) => [k, String((v as unknown[])[0])]),
  )
}

function EventForm({ event }: { event: ShtabEvent | null }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [title, setTitle] = useState(event?.title ?? '')
  const [description, setDescription] = useState(event?.description ?? '')
  const [sphere, setSphere] = useState<string | null>(event ? String(event.sphere) : null)
  const [location, setLocation] = useState(event?.location ?? '')
  const [startsAt, setStartsAt] = useState(event ? toLocalInput(event.starts_at) : '')
  const [endsAt, setEndsAt] = useState(event ? toLocalInput(event.ends_at) : '')
  const [organizer, setOrganizer] = useState<string | null>(
    event ? (event.organizer_squad ? String(event.organizer_squad) : 'hq') : null,
  )
  const [capacity, setCapacity] = useState<number | string>(event?.capacity ?? '')
  const [mode, setMode] = useState<RegistrationMode>(event?.registration_mode ?? 'both')
  const [openToAll, setOpenToAll] = useState(event?.open_to_all_squads ?? true)
  const [points, setPoints] = useState({
    points_participant: event?.points_participant ?? 10,
    points_organizer: event?.points_organizer ?? 20,
    points_winner: event?.points_winner ?? 30,
  })

  const spheres = useQuery({
    queryKey: ['spheres'],
    queryFn: () => api<Sphere[]>('/events/spheres/'),
    staleTime: Infinity,
  })
  const squads = useQuery({
    queryKey: ['squads'],
    queryFn: () => api<Paginated<Squad>>('/org/squads/'),
  })

  const perms = user?.permissions
  const organizerOptions = [
    ...(perms?.can_create_hq_events ? [{ value: 'hq', label: 'Штаб' }] : []),
    ...(squads.data?.results ?? [])
      .filter((s) => s.is_active && (perms?.is_hq_leadership || perms?.commanded_squad_ids.includes(s.id)))
      .map((s) => ({ value: String(s.id), label: `Отряд «${s.name}»` })),
  ]
  const effectiveOrganizer = organizer ?? organizerOptions[0]?.value ?? null
  const isSquadEvent = effectiveOrganizer !== null && effectiveOrganizer !== 'hq'
  const needsReview = isSquadEvent && !perms?.can_review_events
  // стоимость отрядного мероприятия меняет только Штаб
  const pointsEditable = !needsReview

  const save = useMutation({
    mutationFn: async (submit: boolean) => {
      const body = {
        title,
        description,
        sphere: sphere ? Number(sphere) : null,
        location,
        starts_at: startsAt ? fromLocalInput(startsAt) : null,
        ends_at: endsAt ? fromLocalInput(endsAt) : null,
        organizer_squad: isSquadEvent ? Number(effectiveOrganizer) : null,
        capacity: capacity === '' ? null : Number(capacity),
        registration_mode: mode,
        ...(pointsEditable ? points : {}),
        open_to_all_squads: openToAll,
      }
      let saved = await api<ShtabEvent>(event ? `/events/${event.id}/` : '/events/', {
        method: event ? 'PATCH' : 'POST',
        body,
      })
      if (submit) saved = await api<ShtabEvent>(`/events/${saved.id}/submit/`, { method: 'POST' })
      return saved
    },
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
      queryClient.setQueryData(['event', saved.id], saved)
      navigate(`/events/${saved.id}`)
    },
  })

  const errors = fieldErrors(save.error)
  const generalError =
    save.error && Object.keys(errors).length === 0
      ? save.error instanceof ApiError
        ? save.error.message
        : 'Не удалось сохранить'
      : null
  const canSubmit = !event || event.status === 'draft' || event.status === 'rejected'

  const draftButton = canSubmit && (
    <Button variant="default" loading={save.isPending} onClick={() => save.mutate(false)}>
      Сохранить черновик
    </Button>
  )
  const submitButton = (
    <Button type="submit" form="event-form" loading={save.isPending}>
      {!canSubmit ? 'Сохранить' : needsReview ? 'Отправить на согласование' : 'Опубликовать'}
    </Button>
  )

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    save.mutate(canSubmit)
  }

  return (
    <>
      <Anchor className="tap-link" component={Link} to={event ? `/events/${event.id}` : '/events'} size="sm">
        ← {event ? 'К мероприятию' : 'Все мероприятия'}
      </Anchor>
      <Title order={2} mt="xs" mb="md">
        {event ? 'Редактирование' : 'Новое мероприятие'}
      </Title>
      {event?.status === 'rejected' && event.review_comment && (
        <Alert color="red" title="Штаб вернул на доработку" mb="md">
          {event.review_comment}
        </Alert>
      )}
      <Paper withBorder p="lg" maw={760}>
        <form id="event-form" onSubmit={onSubmit}>
          <Stack>
            {generalError && <Alert color="red">{generalError}</Alert>}
            <TextInput
              label="Название"
              required
              value={title}
              onChange={(e) => setTitle(e.currentTarget.value)}
              error={errors.title}
            />
            <SimpleGrid cols={{ base: 1, sm: 2 }}>
              <Select
                label="Организатор"
                data={organizerOptions}
                value={effectiveOrganizer}
                onChange={setOrganizer}
                allowDeselect={false}
                required
                error={errors.organizer_squad}
              />
              <Select
                label="Сфера"
                data={(spheres.data ?? []).map((s) => ({ value: String(s.id), label: s.name }))}
                value={sphere}
                onChange={setSphere}
                required
                error={errors.sphere}
              />
            </SimpleGrid>
            <TextInput
              label="Место проведения"
              required
              value={location}
              onChange={(e) => setLocation(e.currentTarget.value)}
              error={errors.location}
            />
            <SimpleGrid cols={{ base: 1, sm: 2 }}>
              <TextInput
                type="datetime-local"
                label="Начало"
                required
                value={startsAt}
                onChange={(e) => setStartsAt(e.currentTarget.value)}
                error={errors.starts_at}
              />
              <TextInput
                type="datetime-local"
                label="Окончание"
                required
                value={endsAt}
                min={startsAt || undefined}
                onChange={(e) => setEndsAt(e.currentTarget.value)}
                error={errors.ends_at}
              />
            </SimpleGrid>
            <Textarea
              label="Описание"
              autosize
              minRows={3}
              value={description}
              onChange={(e) => setDescription(e.currentTarget.value)}
            />
            <SimpleGrid cols={{ base: 1, sm: 2 }}>
              <Select
                label="Запись"
                data={REGISTRATION_MODES}
                value={mode}
                onChange={(v) => v && setMode(v as RegistrationMode)}
                allowDeselect={false}
              />
              <NumberInput
                label="Лимит участников"
                placeholder="Без ограничений"
                min={1}
                value={capacity}
                onChange={setCapacity}
                error={errors.capacity}
              />
            </SimpleGrid>
            <SimpleGrid cols={{ base: 1, xs: 3 }}>
              {(
                [
                  ['points_participant', 'Баллы участнику'],
                  ['points_organizer', 'Организатору'],
                  ['points_winner', 'Победителю'],
                ] as const
              ).map(([key, label]) => (
                <NumberInput
                  key={key}
                  label={label}
                  min={0}
                  max={500}
                  value={points[key]}
                  disabled={!pointsEditable}
                  onChange={(v) => setPoints((p) => ({ ...p, [key]: Number(v) || 0 }))}
                  error={errors[key]}
                />
              ))}
            </SimpleGrid>
            {!pointsEditable && (
              <Text size="xs" c="dimmed" mt={-8}>
                Баллы за отрядное мероприятие задаёт Штаб.
              </Text>
            )}
            {isSquadEvent && (
              <Checkbox
                label="Открыто для бойцов всех отрядов"
                checked={openToAll}
                onChange={(e) => setOpenToAll(e.currentTarget.checked)}
              />
            )}
            <Group justify="flex-end" mt="sm" visibleFrom="sm">
              {draftButton}
              {submitButton}
            </Group>
          </Stack>
        </form>
      </Paper>
      <BottomBar>
        {draftButton}
        {submitButton}
      </BottomBar>
    </>
  )
}
