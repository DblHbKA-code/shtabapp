import { Alert, Button, NumberInput, SimpleGrid, Stack, TextInput } from '@mantine/core'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import type { Member } from '../types'
import { MobileModal } from './MobileModal'

/** Правка анкеты бойца. Форма монтируется по key, чтобы поля брались из актуальных данных. */
export function EditMemberModal({ member, onClose }: { member: Member | null; onClose: () => void }) {
  if (!member) return null
  return <EditForm key={member.user_id} member={member} onClose={onClose} />
}

function EditForm({ member, onClose }: { member: Member; onClose: () => void }) {
  const queryClient = useQueryClient()
  const [form, setForm] = useState({
    last_name: member.last_name ?? '',
    first_name: member.first_name ?? '',
    middle_name: member.middle_name ?? '',
    phone: member.phone ?? '',
    faculty: member.faculty ?? '',
    study_group: member.study_group ?? '',
  })
  const [course, setCourse] = useState<number | string>(member.course ?? '')

  const mutation = useMutation({
    mutationFn: () =>
      api(`/org/users/${member.user_id}/`, {
        method: 'PATCH',
        body: { ...form, course: course === '' ? null : Number(course) },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['squad'] })
      onClose()
    },
  })

  const field = (key: keyof typeof form) => ({
    value: form[key],
    onChange: (e: React.ChangeEvent<HTMLInputElement>) => {
      const value = e.currentTarget.value
      setForm((f) => ({ ...f, [key]: value }))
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
      title={`Анкета: ${member.full_name}`}
      size="lg"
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
            <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
          )}
          <SimpleGrid cols={{ base: 1, sm: 3 }}>
            <TextInput label="Фамилия" required {...field('last_name')} />
            <TextInput label="Имя" required {...field('first_name')} />
            <TextInput label="Отчество" {...field('middle_name')} />
          </SimpleGrid>
          <SimpleGrid cols={{ base: 1, sm: 2 }}>
            <TextInput label="Телефон" {...field('phone')} />
            <TextInput label="Факультет" {...field('faculty')} />
            <TextInput label="Группа" {...field('study_group')} />
            <NumberInput label="Курс" min={1} max={6} value={course} onChange={setCourse} />
          </SimpleGrid>
        </Stack>
    </MobileModal>
  )
}
