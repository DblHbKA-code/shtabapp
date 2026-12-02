import { Alert, Button, NumberInput, Select, SimpleGrid, Stack, TextInput } from '@mantine/core'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { MobileModal } from './MobileModal'
import { POSITIONS, type Credentials, type Member, type Position } from '../types'

const EMPTY = { last_name: '', first_name: '', middle_name: '', phone: '', faculty: '', study_group: '' }

export function AddMemberModal({
  squadId,
  opened,
  onClose,
  canAppointCommand,
  onCreated,
}: {
  squadId: number
  opened: boolean
  onClose: () => void
  canAppointCommand: boolean
  onCreated: (c: Credentials) => void
}) {
  const queryClient = useQueryClient()
  const [form, setForm] = useState(EMPTY)
  const [course, setCourse] = useState<number | string>('')
  const [position, setPosition] = useState<Position>('fighter')

  const mutation = useMutation({
    mutationFn: () =>
      api<{ member: Member; username: string; password: string }>(
        `/org/squads/${squadId}/members/`,
        {
          method: 'POST',
          body: { ...form, course: course === '' ? null : Number(course), position },
        },
      ),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['squad', squadId] })
      queryClient.invalidateQueries({ queryKey: ['squads'] })
      onCreated({ full_name: data.member.full_name, username: data.username, password: data.password })
      setForm(EMPTY)
      setCourse('')
      setPosition('fighter')
      onClose()
    },
  })

  const field = (key: keyof typeof EMPTY) => ({
    value: form[key],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => {
      // значение читаем сразу: к моменту вызова updater currentTarget уже null
      const value = e.currentTarget.value
      setForm((f) => ({ ...f, [key]: value }))
    },
  })

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    mutation.mutate()
  }

  const positions = POSITIONS.filter((p) => canAppointCommand || !p.command)

  return (
    <MobileModal
      opened={opened}
      onClose={onClose}
      title="Новый боец"
      size="lg"
      onSubmit={onSubmit}
      footer={
        <>
          <Button variant="default" onClick={onClose}>
            Отмена
          </Button>
          <Button type="submit" loading={mutation.isPending}>
            Создать аккаунт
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
          <SimpleGrid cols={{ base: 1, sm: 3 }}>
            <TextInput label="Фамилия" required {...field('last_name')} />
            <TextInput label="Имя" required {...field('first_name')} />
            <TextInput label="Отчество" {...field('middle_name')} />
          </SimpleGrid>
          <SimpleGrid cols={{ base: 1, sm: 2 }}>
            <TextInput label="Телефон" {...field('phone')} />
            <TextInput label="Факультет" {...field('faculty')} />
            <TextInput label="Группа" placeholder="Например, АГ2401" {...field('study_group')} />
            <NumberInput label="Курс" min={1} max={6} value={course} onChange={setCourse} />
          </SimpleGrid>
          <Select
            label="Должность"
            data={positions}
            value={position}
            onChange={(v) => v && setPosition(v as Position)}
            allowDeselect={false}
          />
        </Stack>
    </MobileModal>
  )
}
