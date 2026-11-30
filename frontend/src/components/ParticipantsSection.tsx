import { ActionIcon, Alert, Badge, Button, Checkbox, Group, Loader, Select, Table, Text, Title } from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { PARTICIPATION_ROLES, type Participation, type ParticipationRole, type ShtabEvent } from '../types'
import { AddParticipantsModal } from './AddParticipantsModal'

type Draft = Record<number, { attended: boolean; role: ParticipationRole }>

export function ParticipantsSection({ event }: { event: ShtabEvent }) {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const perms = event.permissions!
  const [adding, setAdding] = useState(false)
  const [draft, setDraft] = useState<Draft>({})
  const [error, setError] = useState<string | null>(null)

  const participants = useQuery({
    queryKey: ['event', event.id, 'participants'],
    queryFn: () => api<Participation[]>(`/events/${event.id}/participants/`),
  })

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['event', event.id] })
    queryClient.invalidateQueries({ queryKey: ['events'] })
  }
  const onError = (err: unknown) => setError(err instanceof ApiError ? err.message : 'Ошибка')

  const save = useMutation({
    mutationFn: () =>
      api<Participation[]>(`/events/${event.id}/attendance/`, {
        method: 'POST',
        body: { items: Object.entries(draft).map(([id, v]) => ({ id: Number(id), ...v })) },
      }),
    onSuccess: () => {
      setDraft({})
      setError(null)
      refresh()
    },
    onError,
  })
  const remove = useMutation({
    mutationFn: (id: number) => api(`/events/${event.id}/participants/${id}/`, { method: 'DELETE' }),
    onSuccess: () => {
      setError(null)
      refresh()
    },
    onError,
  })

  const commanded = user?.permissions.commanded_squad_ids ?? []
  const leadership = Boolean(user?.permissions.is_hq_leadership)
  const hqStaff = Boolean(user?.permissions.is_hq_staff)
  const canMarkRow = (p: Participation) =>
    perms.can_mark_attendance &&
    (leadership || (event.organizer_squad === null && hqStaff) || (p.squad !== null && commanded.includes(p.squad)))
  const canRemoveRow = (p: Participation) =>
    !p.attended &&
    ((p.user_id === user?.id && !event.has_started) ||
      canMarkRow(p) ||
      (p.squad !== null && perms.registrable_squad_ids.includes(p.squad)))

  const list = participants.data ?? []
  const value = (p: Participation) => draft[p.id] ?? { attended: p.attended, role: p.role }
  const change = (p: Participation, patch: Partial<{ attended: boolean; role: ParticipationRole }>) =>
    setDraft((d) => ({ ...d, [p.id]: { ...value(p), ...patch } }))
  const dirty = Object.keys(draft).length > 0
  const anyMarkable = list.some(canMarkRow)

  // группировка по отрядам
  const groups = new Map<string, Participation[]>()
  for (const p of list) {
    const key = p.squad_name ?? 'Без отряда'
    groups.set(key, [...(groups.get(key) ?? []), p])
  }

  return (
    <>
      <Group justify="space-between" mb="xs" mt="xl">
        <Title order={4}>
          Участники · {list.length}
          {event.capacity != null ? ` из ${event.capacity}` : ''}
          {event.has_started ? ` · были: ${event.attended_count}` : ''}
        </Title>
        {perms.registrable_squad_ids.length > 0 && (
          <Button size="xs" variant="light" onClick={() => setAdding(true)}>
            Заявить бойцов
          </Button>
        )}
      </Group>

      {error && (
        <Alert color="red" mb="sm" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}
      {perms.can_mark_attendance && anyMarkable && (
        <Text size="sm" c="dimmed" mb="xs">
          Отметьте, кто был на мероприятии, и сохраните.
        </Text>
      )}
      {!event.has_started && commanded.length > 0 && event.status === 'published' && (
        <Text size="sm" c="dimmed" mb="xs">
          Отметить присутствие можно будет после начала мероприятия.
        </Text>
      )}

      {participants.isPending && <Loader size="sm" />}
      {participants.data && list.length === 0 && <Text c="dimmed">Пока никто не записан.</Text>}

      {[...groups.entries()].map(([squadName, rows]) => (
        <div key={squadName}>
          <Text fw={600} size="sm" mt="sm" mb={4}>
            {squadName} · {rows.length}
          </Text>
          <Table.ScrollContainer minWidth={360}>
            <Table verticalSpacing={6}>
              <Table.Tbody>
                {rows.map((p) => {
                  const markable = canMarkRow(p)
                  const v = value(p)
                  return (
                    <Table.Tr key={p.id}>
                      {perms.can_mark_attendance && anyMarkable && (
                        <Table.Td w={36}>
                          <Checkbox
                            aria-label={`Присутствовал: ${p.full_name}`}
                            checked={v.attended}
                            disabled={!markable}
                            onChange={(e) => change(p, { attended: e.currentTarget.checked })}
                          />
                        </Table.Td>
                      )}
                      <Table.Td>
                        <Text size="sm">{p.full_name}</Text>
                      </Table.Td>
                      <Table.Td w={200}>
                        {markable ? (
                          <Select
                            size="xs"
                            data={PARTICIPATION_ROLES}
                            value={v.role}
                            allowDeselect={false}
                            onChange={(r) => r && change(p, { role: r as ParticipationRole })}
                          />
                        ) : (
                          <Group gap={4}>
                            {p.role !== 'participant' && <Badge variant="light">{p.role_display}</Badge>}
                            {p.attended && (
                              <Badge color="green" variant="light">
                                был
                              </Badge>
                            )}
                          </Group>
                        )}
                      </Table.Td>
                      <Table.Td w={40}>
                        {canRemoveRow(p) && (
                          <ActionIcon
                            variant="subtle"
                            color="red"
                            aria-label="Убрать из участников"
                            title="Убрать из участников"
                            onClick={() => {
                              if (window.confirm(`Убрать ${p.full_name} из участников?`)) remove.mutate(p.id)
                            }}
                          >
                            ✕
                          </ActionIcon>
                        )}
                      </Table.Td>
                    </Table.Tr>
                  )
                })}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
        </div>
      ))}

      {dirty && (
        <Group mt="sm">
          <Button onClick={() => save.mutate()} loading={save.isPending}>
            Сохранить отметки ({Object.keys(draft).length})
          </Button>
          <Button variant="default" onClick={() => setDraft({})}>
            Сбросить
          </Button>
        </Group>
      )}

      <AddParticipantsModal
        eventId={event.id}
        squadIds={perms.registrable_squad_ids}
        registeredUserIds={new Set(list.map((p) => p.user_id))}
        opened={adding}
        onClose={() => setAdding(false)}
      />
    </>
  )
}
