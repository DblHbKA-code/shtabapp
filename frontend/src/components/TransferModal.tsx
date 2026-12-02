import { Alert, Button, Select, Stack, Text } from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import { MobileModal } from './MobileModal'
import { POSITIONS, type Member, type Paginated, type Position, type Squad } from '../types'

/** Перевод бойца в другой отряд (руководство Штаба). Прежнее членство остаётся в истории. */
export function TransferModal({
  member,
  currentSquadId,
  onClose,
}: {
  member: Member | null
  currentSquadId: number
  onClose: () => void
}) {
  if (!member) return null
  return <TransferForm key={member.user_id} member={member} currentSquadId={currentSquadId} onClose={onClose} />
}

function TransferForm({
  member,
  currentSquadId,
  onClose,
}: {
  member: Member
  currentSquadId: number
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [squad, setSquad] = useState<string | null>(null)
  const [position, setPosition] = useState<Position>('fighter')
  const squads = useQuery({ queryKey: ['squads'], queryFn: () => api<Paginated<Squad>>('/org/squads/') })

  const mutation = useMutation({
    mutationFn: () =>
      api(`/org/users/${member.user_id}/transfer/`, {
        method: 'POST',
        body: { squad: Number(squad), position },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['squad'] })
      queryClient.invalidateQueries({ queryKey: ['squads'] })
      onClose()
    },
  })

  const options = (squads.data?.results ?? [])
    .filter((s) => s.is_active && s.id !== currentSquadId)
    .map((s) => ({ value: String(s.id), label: s.name }))

  return (
    <MobileModal
      opened
      onClose={onClose}
      title={`Перевод: ${member.full_name}`}
      footer={
        <>
          <Button variant="default" onClick={onClose}>
            Отмена
          </Button>
          <Button disabled={!squad} loading={mutation.isPending} onClick={() => mutation.mutate()}>
            Перевести
          </Button>
        </>
      }
    >
      <Stack>
        <Text size="sm" c="dimmed">
          Прежнее членство сохранится в истории с датой выбытия, баллы и значки остаются у бойца.
        </Text>
        {mutation.error && (
          <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
        )}
        <Select label="В отряд" data={options} value={squad} onChange={setSquad} searchable />
        <Select
          label="Должность"
          data={POSITIONS}
          value={position}
          onChange={(v) => v && setPosition(v as Position)}
          allowDeselect={false}
        />
      </Stack>
    </MobileModal>
  )
}
