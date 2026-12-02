import {
  ActionIcon, Alert, Button, Group, Modal, Select, Stack, Table, Text, TextInput, Title,
} from '@mantine/core'
import { useDebouncedValue } from '@mantine/hooks'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { CredentialsModal } from '../components/CredentialsModal'
import { ListSkeleton } from '../components/Skeletons'
import { HQ_ROLES, type Credentials, type HQPosition, type HQRole, type Paginated, type UserBrief } from '../types'

const ROLE_ORDER = Object.fromEntries(HQ_ROLES.map((r, i) => [r.value, i]))

function AddPositionModal({ opened, onClose }: { opened: boolean; onClose: () => void }) {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [debounced] = useDebouncedValue(search, 300)
  const [userId, setUserId] = useState<string | null>(null)
  const [role, setRole] = useState<HQRole>('specialist')
  const [direction, setDirection] = useState('')
  const [rsoDirection, setRsoDirection] = useState<string | null>('ssho')

  const users = useQuery({
    queryKey: ['users', debounced],
    queryFn: () => api<Paginated<UserBrief>>(`/org/users/?search=${encodeURIComponent(debounced)}`),
    enabled: opened,
  })

  const mutation = useMutation({
    mutationFn: () =>
      api('/org/hq-positions/', {
        method: 'POST',
        body: {
          user: Number(userId),
          role,
          direction,
          rso_direction: role === 'direction_head' ? rsoDirection : '',
        },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['hq-positions'] })
      setUserId(null)
      setDirection('')
      onClose()
    },
  })

  function onSubmit(e: FormEvent) {
    e.preventDefault()
    mutation.mutate()
  }

  return (
    <Modal opened={opened} onClose={onClose} title="Назначить на должность в Штабе">
      <form onSubmit={onSubmit}>
        <Stack>
          {mutation.error && (
            <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
          )}
          <Select
            label="Пользователь"
            placeholder="Начните вводить фамилию"
            searchable
            searchValue={search}
            onSearchChange={setSearch}
            data={(users.data?.results ?? []).map((u) => ({
              value: String(u.id),
              label: u.squad ? `${u.full_name} (${u.squad})` : u.full_name,
            }))}
            value={userId}
            onChange={setUserId}
            filter={({ options }) => options}
            nothingFoundMessage={users.isFetching ? 'Ищем…' : 'Никого не нашли'}
            required
          />
          <Select
            label="Должность"
            data={HQ_ROLES}
            value={role}
            onChange={(v) => v && setRole(v as HQRole)}
            allowDeselect={false}
          />
          {role === 'direction_head' && (
            <Select
              label="Направление РСО"
              description="Определяет лычку на бойцовке"
              data={[
                { value: 'ssho', label: 'ССхО - сельскохозяйственное' },
                { value: 'seo', label: 'СЭО - энергетическое' },
              ]}
              value={rsoDirection}
              onChange={setRsoDirection}
              allowDeselect={false}
            />
          )}
          {(role === 'direction_head' || role === 'specialist') && (
            <TextInput
              label="Направление работы"
              placeholder="Спорт, творчество, ДОБРО…"
              value={direction}
              onChange={(e) => setDirection(e.currentTarget.value)}
            />
          )}
          <Group justify="flex-end">
            <Button variant="default" onClick={onClose}>
              Отмена
            </Button>
            <Button type="submit" disabled={!userId} loading={mutation.isPending}>
              Назначить
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  )
}

function NewAccountModal({
  opened,
  onClose,
  onCreated,
}: {
  opened: boolean
  onClose: () => void
  onCreated: (c: Credentials) => void
}) {
  const [lastName, setLastName] = useState('')
  const [firstName, setFirstName] = useState('')
  const [middleName, setMiddleName] = useState('')
  const mutation = useMutation({
    mutationFn: () =>
      api<{ user: UserBrief; username: string; password: string }>('/org/users/', {
        method: 'POST',
        body: { last_name: lastName, first_name: firstName, middle_name: middleName },
      }),
    onSuccess: (r) => {
      onCreated({ full_name: r.user.full_name, username: r.username, password: r.password })
      setLastName('')
      setFirstName('')
      setMiddleName('')
      onClose()
    },
  })

  return (
    <Modal opened={opened} onClose={onClose} title="Аккаунт без отряда">
      <form
        onSubmit={(e) => {
          e.preventDefault()
          mutation.mutate()
        }}
      >
        <Stack>
          <Text size="sm" c="dimmed">
            Для специалистов Штаба, которые не состоят в отрядах. Бойцов добавляйте через страницу отряда.
          </Text>
          {mutation.error && (
            <Alert color="red">{mutation.error instanceof ApiError ? mutation.error.message : 'Ошибка'}</Alert>
          )}
          <TextInput label="Фамилия" required value={lastName} onChange={(e) => setLastName(e.currentTarget.value)} />
          <TextInput label="Имя" required value={firstName} onChange={(e) => setFirstName(e.currentTarget.value)} />
          <TextInput label="Отчество" value={middleName} onChange={(e) => setMiddleName(e.currentTarget.value)} />
          <Group justify="flex-end">
            <Button variant="default" onClick={onClose}>
              Отмена
            </Button>
            <Button type="submit" loading={mutation.isPending}>
              Создать
            </Button>
          </Group>
        </Stack>
      </form>
    </Modal>
  )
}

export function HQPage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const isLeadership = Boolean(user?.permissions.is_hq_leadership)
  const [adding, setAdding] = useState(false)
  const [creatingAccount, setCreatingAccount] = useState(false)
  const [credentials, setCredentials] = useState<Credentials[] | null>(null)

  const { data, isPending, error } = useQuery({
    queryKey: ['hq-positions'],
    queryFn: () => api<Paginated<HQPosition>>('/org/hq-positions/'),
  })
  const remove = useMutation({
    mutationFn: (id: number) => api(`/org/hq-positions/${id}/`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['hq-positions'] }),
  })

  const positions = [...(data?.results ?? [])].sort(
    (a, b) => ROLE_ORDER[a.role] - ROLE_ORDER[b.role] || a.user_full_name.localeCompare(b.user_full_name, 'ru'),
  )

  return (
    <>
      <Group justify="space-between" mb="md">
        <Title order={2}>Штаб</Title>
        {isLeadership && (
          <Group gap="xs">
            <Button onClick={() => setAdding(true)}>Назначить</Button>
            <Button variant="light" onClick={() => setCreatingAccount(true)}>
              Новый аккаунт
            </Button>
          </Group>
        )}
      </Group>
      {isPending && <ListSkeleton rows={4} height={44} />}
      {error && <Alert color="red">Не удалось загрузить состав Штаба</Alert>}
      {data && positions.length === 0 && (
        <Stack gap="xs" align="flex-start">
          <Text c="dimmed">Должности в Штабе ещё не назначены.</Text>
          {isLeadership && (
            <Button variant="light" onClick={() => setAdding(true)}>
              Назначить первого
            </Button>
          )}
        </Stack>
      )}
      {positions.length > 0 && (
        <Table.ScrollContainer minWidth={420}>
          <Table striped>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Должность</Table.Th>
                <Table.Th>ФИО</Table.Th>
                <Table.Th>Направление</Table.Th>
                {isLeadership && <Table.Th w={40} />}
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {positions.map((p) => (
                <Table.Tr key={p.id}>
                  <Table.Td>{p.role_display}</Table.Td>
                  <Table.Td>{p.user_full_name}</Table.Td>
                  <Table.Td>
                    {[p.rso_direction === 'ssho' ? 'ССхО' : p.rso_direction === 'seo' ? 'СЭО' : '', p.direction]
                      .filter(Boolean)
                      .join(' · ') || '-'}
                  </Table.Td>
                  {isLeadership && (
                    <Table.Td>
                      <ActionIcon
                        variant="subtle"
                        color="red"
                        aria-label="Снять с должности"
                        title="Снять с должности"
                        onClick={() => {
                          if (window.confirm(`Снять ${p.user_full_name} с должности «${p.role_display}»?`))
                            remove.mutate(p.id)
                        }}
                      >
                        ✕
                      </ActionIcon>
                    </Table.Td>
                  )}
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}
      <AddPositionModal opened={adding} onClose={() => setAdding(false)} />
      <NewAccountModal
        opened={creatingAccount}
        onClose={() => setCreatingAccount(false)}
        onCreated={(c) => setCredentials([c])}
      />
      <CredentialsModal items={credentials} onClose={() => setCredentials(null)} />
    </>
  )
}
