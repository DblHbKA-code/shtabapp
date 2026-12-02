import { Alert, Button, NumberInput, Select, Stack, Textarea, TextInput } from '@mantine/core'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { MobileModal } from './MobileModal'
import { DIRECTIONS, type Direction, type Squad } from '../types'

/** Создание (squad = null) или редактирование отряда. */
export function SquadFormModal({
  squad,
  opened,
  onClose,
}: {
  squad: Squad | null
  opened: boolean
  onClose: () => void
}) {
  // Форма монтируется заново при каждом открытии и берёт значения из squad
  return opened ? <SquadForm squad={squad} onClose={onClose} /> : null
}

function SquadForm({ squad, onClose }: { squad: Squad | null; onClose: () => void }) {
  const queryClient = useQueryClient()
  const [name, setName] = useState(squad?.name ?? '')
  const [direction, setDirection] = useState<Direction>(squad?.direction ?? 'sso')
  const [year, setYear] = useState<number | string>(squad?.founded_year ?? '')
  const [description, setDescription] = useState(squad?.description ?? '')

  const mutation = useMutation({
    mutationFn: () =>
      api<Squad>(squad ? `/org/squads/${squad.id}/` : '/org/squads/', {
        method: squad ? 'PATCH' : 'POST',
        body: { name, direction, description, founded_year: year === '' ? null : Number(year) },
      }),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['squads'] })
      queryClient.invalidateQueries({ queryKey: ['squad', saved.id] })
      onClose()
    },
  })

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    mutation.mutate()
  }

  return (
    <MobileModal
      opened
      onClose={onClose}
      title={squad ? 'Редактировать отряд' : 'Новый отряд'}
      onSubmit={onSubmit}
      footer={
        <>
          <Button variant="default" onClick={onClose}>
            Отмена
          </Button>
          <Button type="submit" loading={mutation.isPending}>
            Сохранить
          </Button>
        </>
      }
    >
      <Stack>
        {mutation.error && (
          <Alert color="red">
            {mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}
          </Alert>
        )}
        <TextInput label="Название" required value={name} onChange={(e) => setName(e.currentTarget.value)} />
        <Select
          label="Направление"
          data={DIRECTIONS}
          value={direction}
          onChange={(v) => v && setDirection(v as Direction)}
          allowDeselect={false}
        />
        <NumberInput label="Год основания" min={1950} max={2100} value={year} onChange={setYear} />
        <Textarea
          label="Описание"
          autosize
          minRows={2}
          value={description}
          onChange={(e) => setDescription(e.currentTarget.value)}
        />
      </Stack>
    </MobileModal>
  )
}
