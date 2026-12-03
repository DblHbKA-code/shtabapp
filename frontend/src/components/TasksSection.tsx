import { ActionIcon, Alert, Button, Group, Loader, Paper, Select, Stack, Text, TextInput, Title } from '@mantine/core'
import { useDebouncedValue } from '@mantine/hooks'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { formatDate } from '../format'
import { TASK_STATUSES, type EventTask, type Paginated, type ShtabEvent, type TaskStatus, type UserBrief } from '../types'

function NewTaskForm({ eventId, onDone }: { eventId: number; onDone: () => void }) {
  const [title, setTitle] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [assignee, setAssignee] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [debounced] = useDebouncedValue(search, 300)

  const users = useQuery({
    queryKey: ['users', debounced],
    queryFn: () => api<Paginated<UserBrief>>(`/org/users/?search=${encodeURIComponent(debounced)}`),
  })
  const mutation = useMutation({
    mutationFn: () =>
      api(`/events/${eventId}/tasks/`, {
        method: 'POST',
        body: { title, assignee: assignee ? Number(assignee) : null, due_date: dueDate || null },
      }),
    onSuccess: () => {
      setTitle('')
      setDueDate('')
      setAssignee(null)
      onDone()
    },
  })

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    mutation.mutate()
  }

  return (
    <Paper withBorder p="sm" mt="sm">
      <form onSubmit={onSubmit}>
        <Stack gap="xs">
          {mutation.error && (
            <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
          )}
          <TextInput placeholder="Что нужно сделать" required value={title} onChange={(e) => setTitle(e.currentTarget.value)} />
          <Group grow align="flex-start" className="stack-fields">
            <Select
              placeholder="Ответственный"
              searchable
              clearable
              searchValue={search}
              onSearchChange={setSearch}
              data={(users.data?.results ?? []).map((u) => ({ value: String(u.id), label: u.full_name }))}
              value={assignee}
              onChange={setAssignee}
              filter={({ options }) => options}
              nothingFoundMessage="Никого не нашли"
            />
            <TextInput type="date" value={dueDate} onChange={(e) => setDueDate(e.currentTarget.value)} />
          </Group>
          <Group justify="flex-end">
            <Button type="submit" size="xs" loading={mutation.isPending}>
              Добавить задачу
            </Button>
          </Group>
        </Stack>
      </form>
    </Paper>
  )
}

export function TasksSection({ event }: { event: ShtabEvent }) {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const canManage = Boolean(event.permissions?.can_manage_tasks)
  const [error, setError] = useState<string | null>(null)

  const tasks = useQuery({
    queryKey: ['event', event.id, 'tasks'],
    queryFn: () => api<EventTask[]>(`/events/${event.id}/tasks/`),
  })
  const refresh = () => {
    setError(null)
    queryClient.invalidateQueries({ queryKey: ['event', event.id, 'tasks'] })
    queryClient.invalidateQueries({ queryKey: ['my-tasks'] })
  }
  const onError = (err: unknown) => setError(err instanceof ApiError ? err.message : 'Ошибка')

  const setStatus = useMutation({
    mutationFn: ({ id, status }: { id: number; status: TaskStatus }) =>
      api(`/events/tasks/${id}/`, { method: 'PATCH', body: { status } }),
    onSuccess: refresh,
    onError,
  })
  const remove = useMutation({
    mutationFn: (id: number) => api(`/events/tasks/${id}/`, { method: 'DELETE' }),
    onSuccess: refresh,
    onError,
  })

  const list = tasks.data ?? []
  if (!canManage && list.length === 0) return null
  const done = list.filter((t) => t.status === 'done').length

  return (
    <>
      <Title order={4} mt="xl" mb="xs">
        Подготовка · {done} из {list.length}
      </Title>
      {error && (
        <Alert color="red" mb="sm" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}
      {tasks.isPending && <Loader size="sm" />}
      <Stack gap={6}>
        {list.map((t) => {
          const editable = canManage || t.assignee === user?.id
          return (
            <Group key={t.id} justify="space-between" wrap="nowrap" gap="xs">
              <div style={{ minWidth: 0 }}>
                <Text size="sm" td={t.status === 'done' ? 'line-through' : undefined} c={t.status === 'done' ? 'dimmed' : undefined}>
                  {t.title}
                </Text>
                <Text size="xs" c="dimmed">
                  {t.assignee_name ?? 'без ответственного'}
                  {t.due_date ? ` · до ${formatDate(t.due_date)}` : ''}
                </Text>
              </div>
              <Group gap={4} wrap="nowrap">
                {editable ? (
                  <Select
                    size="xs"
                    w={140}
                    data={TASK_STATUSES}
                    value={t.status}
                    allowDeselect={false}
                    onChange={(v) => v && v !== t.status && setStatus.mutate({ id: t.id, status: v as TaskStatus })}
                  />
                ) : (
                  <Text size="xs">{t.status_display}</Text>
                )}
                {canManage && (
                  <ActionIcon
                    variant="subtle"
                    color="red"
                    aria-label="Удалить задачу"
                    onClick={() => window.confirm(`Удалить задачу «${t.title}»?`) && remove.mutate(t.id)}
                  >
                    ✕
                  </ActionIcon>
                )}
              </Group>
            </Group>
          )
        })}
      </Stack>
      {canManage && <NewTaskForm eventId={event.id} onDone={refresh} />}
    </>
  )
}
