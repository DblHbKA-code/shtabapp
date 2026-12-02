import { Alert, Button, Checkbox, Loader, ScrollArea, Select, Stack, Text } from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import { MobileModal } from './MobileModal'
import type { Member, Paginated, Participation, Squad } from '../types'

/** Командный состав заявляет бойцов своего отряда. */
export function AddParticipantsModal({
  eventId,
  squadIds,
  registeredUserIds,
  opened,
  onClose,
}: {
  eventId: number
  squadIds: number[]
  registeredUserIds: Set<number>
  opened: boolean
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [squadId, setSquadId] = useState<string | null>(squadIds.length === 1 ? String(squadIds[0]) : null)
  const [selected, setSelected] = useState<number[]>([])

  const squads = useQuery({
    queryKey: ['squads'],
    queryFn: () => api<Paginated<Squad>>('/org/squads/'),
    enabled: opened && squadIds.length > 1,
  })
  const members = useQuery({
    queryKey: ['squad', Number(squadId), 'members'],
    queryFn: () => api<Member[]>(`/org/squads/${squadId}/members/`),
    enabled: opened && squadId !== null,
  })
  const available = (members.data ?? [])
    .filter((m) => !registeredUserIds.has(m.user_id))
    .sort((a, b) => a.full_name.localeCompare(b.full_name, 'ru'))

  const mutation = useMutation({
    mutationFn: () =>
      api<Participation[]>(`/events/${eventId}/participants/`, {
        method: 'POST',
        body: { user_ids: selected },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['event', eventId] })
      queryClient.invalidateQueries({ queryKey: ['events'] })
      close()
    },
  })

  function close() {
    setSelected([])
    mutation.reset()
    onClose()
  }

  const allSelected = available.length > 0 && selected.length === available.length

  return (
    <MobileModal
      opened={opened}
      onClose={close}
      title="Заявить бойцов"
      footer={
        <>
          <Button variant="default" onClick={close}>
            Отмена
          </Button>
          <Button disabled={selected.length === 0} loading={mutation.isPending} onClick={() => mutation.mutate()}>
            Заявить{selected.length ? ` (${selected.length})` : ''}
          </Button>
        </>
      }
    >
      <Stack>
        {squadIds.length > 1 && (
          <Select
            label="Отряд"
            data={(squads.data?.results ?? [])
              .filter((s) => squadIds.includes(s.id))
              .map((s) => ({ value: String(s.id), label: s.name }))}
            value={squadId}
            onChange={(v) => {
              setSquadId(v)
              setSelected([])
            }}
          />
        )}
        {mutation.error && (
          <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
        )}
        {members.isFetching && <Loader size="sm" />}
        {squadId && members.data && available.length === 0 && (
          <Text c="dimmed" size="sm">
            Все бойцы отряда уже записаны.
          </Text>
        )}
        {available.length > 0 && (
          <>
            <Checkbox
              label="Выбрать всех"
              checked={allSelected}
              indeterminate={selected.length > 0 && !allSelected}
              onChange={() => setSelected(allSelected ? [] : available.map((m) => m.user_id))}
            />
            <ScrollArea.Autosize mah={360}>
              <Stack gap="xs">
                {available.map((m) => (
                  <Checkbox
                    key={m.user_id}
                    label={`${m.full_name} · ${m.position_display}`}
                    checked={selected.includes(m.user_id)}
                    onChange={(e) => {
                      const checked = e.currentTarget.checked
                      setSelected((s) => (checked ? [...s, m.user_id] : s.filter((x) => x !== m.user_id)))
                    }}
                  />
                ))}
              </Stack>
            </ScrollArea.Autosize>
          </>
        )}
      </Stack>
    </MobileModal>
  )
}
