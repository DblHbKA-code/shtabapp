import { Alert, Button, FileButton, Group, Paper, Stack, Text } from '@mantine/core'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import type { ShtabEvent } from '../types'
import { BadgeIcon } from './BadgeIcon'

/** Значок мероприятия и сколько баллов оно даёт; организатор загружает свой дизайн. */
export function EventBadgeSection({ event }: { event: ShtabEvent }) {
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const canEdit = Boolean(event.permissions?.can_edit)

  const mutation = useMutation({
    mutationFn: (file: File | null) => {
      if (!file) return api<ShtabEvent>(`/events/${event.id}/badge/`, { method: 'DELETE' })
      const body = new FormData()
      body.append('image', file)
      return api<ShtabEvent>(`/events/${event.id}/badge/`, { method: 'POST', body })
    },
    onSuccess: (data) => {
      setError(null)
      queryClient.setQueryData(['event', event.id], data)
      queryClient.invalidateQueries({ queryKey: ['profile'] })
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : 'Не удалось загрузить'),
  })

  return (
    <Paper withBorder p="md" mb="md">
      <Group align="flex-start" wrap="nowrap">
        <BadgeIcon title={event.title} sphere={event.sphere_name} date={event.starts_at} image={event.badge} size={72} />
        <Stack gap={4} style={{ flex: 1 }}>
          <Text fw={600}>Значок и баллы</Text>
          <Text size="sm">
            Участнику <b>{event.points_participant}</b> · организатору <b>{event.points_organizer}</b> · победителю{' '}
            <b>{event.points_winner}</b>
          </Text>
          <Text size="xs" c="dimmed">
            Значок и баллы бойцы получают, когда отмечено их присутствие.
            {!event.badge && ' Пока значок нарисован автоматически.'}
          </Text>
          {error && <Alert color="red">{error}</Alert>}
          {canEdit && (
            <Group gap="xs" mt={4}>
              <FileButton onChange={(f) => f && mutation.mutate(f)} accept="image/png,image/jpeg,image/webp">
                {(props) => (
                  <Button size="xs" variant="light" loading={mutation.isPending} {...props}>
                    {event.badge ? 'Заменить значок' : 'Загрузить свой значок'}
                  </Button>
                )}
              </FileButton>
              {event.badge && (
                <Button size="xs" variant="subtle" color="gray" onClick={() => mutation.mutate(null)}>
                  Убрать
                </Button>
              )}
              <Text size="xs" c="dimmed">
                Квадратная картинка PNG/JPG до 2 МБ
              </Text>
            </Group>
          )}
        </Stack>
      </Group>
    </Paper>
  )
}
