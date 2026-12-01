import {
  ActionIcon, Alert, Button, Checkbox, Group, Modal, NumberInput, Paper, SimpleGrid, Stack, Text, TextInput, Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import type { LaborSemester, Member } from '../types'

/**
 * Целина отряда: трудовые семестры и кто их отработал.
 * Отработавшие получают на бойцовке целинный кирпич (за год) и годичку.
 */
export function SemestersSection({ squadId, members, canManage }: {
  squadId: number
  members: Member[]
  canManage: boolean
}) {
  const queryClient = useQueryClient()
  const [editing, setEditing] = useState<LaborSemester | 'new' | null>(null)
  const query = useQuery({
    queryKey: ['semesters', squadId],
    queryFn: () => api<LaborSemester[]>(`/game/semesters/?squad=${squadId}`),
  })
  const remove = useMutation({
    mutationFn: (id: number) => api(`/game/semesters/${id}/`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['semesters', squadId] }),
  })
  const list = query.data ?? []
  if (!canManage && list.length === 0) return null

  return (
    <>
      <Group justify="space-between" mt="xl" mb="xs">
        <Title order={4}>Целина · {list.length}</Title>
        {canManage && (
          <Button size="xs" variant="light" onClick={() => setEditing('new')}>
            Добавить трудовой семестр
          </Button>
        )}
      </Group>
      {list.length === 0 && (
        <Text c="dimmed" size="sm">
          Отработавшие целину получают на бойцовке кирпич и годичку.
        </Text>
      )}
      <Stack gap="xs">
        {list.map((s) => (
          <Paper key={s.id} withBorder p="sm">
            <Group justify="space-between" wrap="nowrap">
              <div>
                <Text fw={600}>
                  {s.year} · {s.location}
                </Text>
                <Text size="xs" c="dimmed">
                  {[s.employer, s.project].filter(Boolean).join(' · ') || 'работодатель не указан'} · отработали:{' '}
                  {s.participants.length}
                </Text>
              </div>
              {canManage && (
                <Group gap={4} wrap="nowrap">
                  <Button size="compact-xs" variant="light" onClick={() => setEditing(s)}>
                    Изменить
                  </Button>
                  <ActionIcon variant="subtle" color="red" aria-label="Удалить семестр"
                    onClick={() => window.confirm(`Удалить целину ${s.year}? Кирпичи и годички пропадут.`) && remove.mutate(s.id)}>
                    ✕
                  </ActionIcon>
                </Group>
              )}
            </Group>
          </Paper>
        ))}
      </Stack>
      {editing && (
        <SemesterModal squadId={squadId} members={members} semester={editing === 'new' ? null : editing}
          onClose={() => setEditing(null)} />
      )}
    </>
  )
}

function SemesterModal({ squadId, members, semester, onClose }: {
  squadId: number
  members: Member[]
  semester: LaborSemester | null
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [year, setYear] = useState<number | string>(() => semester?.year ?? new Date().getFullYear())
  const [location, setLocation] = useState(semester?.location ?? '')
  const [employer, setEmployer] = useState(semester?.employer ?? '')
  const [project, setProject] = useState(semester?.project ?? '')
  const [participants, setParticipants] = useState<string[]>((semester?.participants ?? []).map(String))

  // в списке - нынешний состав и те, кто уже отмечен (мог выйти из отряда)
  const options = new Map(members.map((m) => [String(m.user_id), m.full_name]))
  Object.entries(semester?.participant_names ?? {}).forEach(([id, name]) => options.set(id, name))

  const save = useMutation({
    mutationFn: () => {
      const body = { year: Number(year), location, employer, project, participants: participants.map(Number) }
      return semester
        ? api(`/game/semesters/${semester.id}/`, { method: 'PATCH', body })
        : api('/game/semesters/', { method: 'POST', body: { ...body, squad: squadId } })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['semesters', squadId] })
      queryClient.invalidateQueries({ queryKey: ['profile'] })
      onClose()
    },
  })

  return (
    <Modal opened onClose={onClose} title={semester ? `Целина ${semester.year}` : 'Новый трудовой семестр'} size="lg">
      <Stack>
        {save.error && <Alert color="red">{save.error instanceof ApiError ? save.error.message : 'Ошибка'}</Alert>}
        <SimpleGrid cols={{ base: 1, sm: 2 }}>
          <NumberInput label="Год" min={1950} max={2100} value={year} onChange={setYear} disabled={Boolean(semester)} />
          <TextInput label="Место дислокации" required value={location} onChange={(e) => setLocation(e.currentTarget.value)} />
          <TextInput label="Работодатель" value={employer} onChange={(e) => setEmployer(e.currentTarget.value)} />
          <TextInput label="Трудовой проект" placeholder="если был" value={project}
            onChange={(e) => setProject(e.currentTarget.value)} />
        </SimpleGrid>
        <div>
          <Group justify="space-between" mb={4}>
            <Text size="sm" fw={500}>
              Отработали · {participants.length}
            </Text>
            <Button size="compact-xs" variant="subtle"
              onClick={() => setParticipants(participants.length === options.size ? [] : [...options.keys()])}>
              {participants.length === options.size ? 'Снять всех' : 'Отметить всех'}
            </Button>
          </Group>
          <Checkbox.Group value={participants} onChange={setParticipants}>
            <SimpleGrid cols={{ base: 1, sm: 2 }} spacing={6} mah={300} style={{ overflowY: 'auto' }}>
              {[...options.entries()].sort((a, b) => a[1].localeCompare(b[1], 'ru')).map(([id, name]) => (
                <Checkbox key={id} value={id} label={name} />
              ))}
            </SimpleGrid>
          </Checkbox.Group>
        </div>
        <Group justify="flex-end">
          <Button variant="default" onClick={onClose}>
            Отмена
          </Button>
          <Button disabled={!location.trim()} loading={save.isPending} onClick={() => save.mutate()}>
            Сохранить
          </Button>
        </Group>
      </Stack>
    </Modal>
  )
}
