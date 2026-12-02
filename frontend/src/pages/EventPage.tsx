import {
  Alert, Anchor, Badge, Button, Group, Modal, Paper, Stack, Text, Textarea, Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { BottomBar } from '../components/BottomBar'
import { PageSkeleton } from '../components/Skeletons'
import { EventBadgeSection } from '../components/EventBadgeSection'
import { ParticipantsSection } from '../components/ParticipantsSection'
import { ReportSection } from '../components/ReportSection'
import { TasksSection } from '../components/TasksSection'
import { formatRange } from '../format'
import { EVENT_STATUS_COLORS, type ShtabEvent } from '../types'

export function EventPage() {
  const eventId = Number(useParams().id)
  const { user } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const [rejecting, setRejecting] = useState(false)
  const [comment, setComment] = useState('')

  const query = useQuery({
    queryKey: ['event', eventId],
    queryFn: () => api<ShtabEvent>(`/events/${eventId}/`),
  })

  const onSuccess = (data: unknown) => {
    setError(null)
    if (data && typeof data === 'object' && 'id' in data) queryClient.setQueryData(['event', eventId], data)
    queryClient.invalidateQueries({ queryKey: ['event', eventId] })
    queryClient.invalidateQueries({ queryKey: ['events'] })
  }
  const onError = (err: unknown) => setError(err instanceof ApiError ? err.message : 'Не удалось выполнить действие')

  const action = useMutation({
    mutationFn: ({ name, body }: { name: string; body?: unknown }) =>
      api<ShtabEvent>(`/events/${eventId}/${name}/`, { method: 'POST', body }),
    onSuccess: (data) => {
      setRejecting(false)
      setComment('')
      onSuccess(data)
    },
    onError,
  })
  const register = useMutation({
    mutationFn: () => api(`/events/${eventId}/participants/`, { method: 'POST', body: {} }),
    onSuccess,
    onError,
  })
  const unregister = useMutation({
    mutationFn: (pid: number) => api(`/events/${eventId}/participants/${pid}/`, { method: 'DELETE' }),
    onSuccess,
    onError,
  })
  const remove = useMutation({
    mutationFn: () => api(`/events/${eventId}/`, { method: 'DELETE' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['events'] })
      navigate('/events')
    },
    onError,
  })

  if (query.isPending) return <PageSkeleton rows={3} height={120} />
  if (query.error) return <Alert color="red">Мероприятие не найдено или недоступно</Alert>
  const event = query.data
  const perms = event.permissions!
  const busy = action.isPending || register.isPending || unregister.isPending
  const isDraft = event.status === 'draft' || event.status === 'rejected'
  const full = event.capacity != null && event.participants_count >= event.capacity
  const canSubmitDraft = isDraft && perms.can_edit
  const submitLabel =
    event.organizer_squad && !user?.permissions.can_review_events ? 'Отправить на согласование' : 'Опубликовать'
  const submitButton = (
    <Button loading={action.isPending} onClick={() => action.mutate({ name: 'submit' })}>
      {submitLabel}
    </Button>
  )
  // главное действие страницы: на десктопе в потоке, на телефоне в закреплённой панели
  const registerIsAction = Boolean(event.my_participation) || perms.self_registration_error === null
  const registerControls =
    event.status === 'published' ? (
      event.my_participation ? (
        <>
          <Badge size="lg" color="green">
            {event.my_participation.attended ? 'Вы были на мероприятии' : 'Вы записаны'}
          </Badge>
          {!event.has_started && !event.my_participation.attended && (
            <Button
              variant="subtle"
              color="gray"
              loading={unregister.isPending}
              onClick={() => unregister.mutate(event.my_participation!.id)}
            >
              Отписаться
            </Button>
          )}
        </>
      ) : perms.self_registration_error === null ? (
        <Button loading={busy} disabled={full} onClick={() => register.mutate()}>
          {full ? 'Мест нет' : 'Записаться'}
        </Button>
      ) : (
        <Text size="sm" c="dimmed">
          {perms.self_registration_error}
        </Text>
      )
    ) : null

  return (
    <>
      <Anchor className="tap-link" component={Link} to="/events" size="sm">
        ← Все мероприятия
      </Anchor>

      <Group justify="space-between" align="flex-start" mt="xs" mb="sm">
        <div>
          <Title order={2}>{event.title}</Title>
          <Group gap={6} mt={6}>
            <Badge color={EVENT_STATUS_COLORS[event.status]} variant="light">
              {event.status_display}
            </Badge>
            <Badge variant="light" color="gray">
              {event.sphere_name}
            </Badge>
            <Badge variant="light" color={event.organizer_squad ? 'blue' : 'red'}>
              {event.organizer_name}
            </Badge>
          </Group>
        </div>
        {perms.can_edit && (
          <Group gap="xs">
            <Button variant="default" component={Link} to={`/events/${event.id}/edit`}>
              Редактировать
            </Button>
            {isDraft ? (
              <Button
                variant="subtle"
                color="red"
                onClick={() => window.confirm('Удалить черновик?') && remove.mutate()}
              >
                Удалить
              </Button>
            ) : (
              !event.has_ended && (
                <Button
                  variant="subtle"
                  color="red"
                  onClick={() => window.confirm('Отменить мероприятие?') && action.mutate({ name: 'cancel' })}
                >
                  Отменить
                </Button>
              )
            )}
          </Group>
        )}
      </Group>

      {error && (
        <Alert color="red" mb="md" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {event.status === 'rejected' && event.review_comment && (
        <Alert color="red" title="Штаб вернул на доработку" mb="md">
          {event.review_comment}
        </Alert>
      )}
      {isDraft && perms.can_edit && (
        <Alert color="gray" mb="md">
          <Group justify="space-between">
            <Text size="sm">Черновик видят только организаторы и Штаб.</Text>
            <Group visibleFrom="sm">{submitButton}</Group>
          </Group>
        </Alert>
      )}
      {event.status === 'pending' && (
        <Alert color="yellow" mb="md" title="Ждёт согласования Штабом">
          {perms.can_review && (
            <Group mt="xs">
              <Button size="xs" color="green" loading={action.isPending} onClick={() => action.mutate({ name: 'approve' })}>
                Согласовать
              </Button>
              <Button size="xs" variant="light" color="red" onClick={() => setRejecting(true)}>
                Вернуть на доработку
              </Button>
            </Group>
          )}
        </Alert>
      )}

      <Paper withBorder p="md" mb="md">
        <Stack gap={4}>
          <Text>
            <b>Когда:</b> {formatRange(event.starts_at, event.ends_at)}
          </Text>
          <Text>
            <b>Где:</b> {event.location}
          </Text>
          <Text>
            <b>Запись:</b> {event.registration_mode_display}
            {event.organizer_squad && !event.open_to_all_squads ? ' · только для бойцов отряда' : ''}
          </Text>
          <Text size="sm" c="dimmed">
            Создал: {event.created_by_name}
          </Text>
        </Stack>
        {event.description && (
          <Text mt="sm" style={{ whiteSpace: 'pre-wrap' }}>
            {event.description}
          </Text>
        )}
      </Paper>

      {event.status !== 'cancelled' && <EventBadgeSection event={event} />}

      {registerControls && (
        <Group mb="md" visibleFrom={registerIsAction ? 'sm' : undefined}>
          {registerControls}
        </Group>
      )}

      {event.report && <ReportSection eventId={event.id} />}
      {event.status !== 'draft' && <ParticipantsSection event={event} />}
      <TasksSection event={event} />
      {(canSubmitDraft || (registerControls && registerIsAction)) && (
        <BottomBar>{canSubmitDraft ? submitButton : registerControls}</BottomBar>
      )}

      <Modal opened={rejecting} onClose={() => setRejecting(false)} title="Вернуть на доработку">
        <Stack>
          <Textarea
            label="Что исправить"
            required
            autosize
            minRows={3}
            value={comment}
            onChange={(e) => setComment(e.currentTarget.value)}
          />
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setRejecting(false)}>
              Отмена
            </Button>
            <Button
              color="red"
              disabled={comment.trim().length < 3}
              loading={action.isPending}
              onClick={() => action.mutate({ name: 'reject', body: { comment } })}
            >
              Вернуть
            </Button>
          </Group>
        </Stack>
      </Modal>
    </>
  )
}
