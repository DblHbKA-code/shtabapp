import {
  ActionIcon, Alert, Anchor, Badge, Button, Group, Loader, Menu, Select, Stack, Table, Text, Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { canManageSquad, useAuth } from '../auth'
import { AddMemberModal } from '../components/AddMemberModal'
import { CredentialsModal } from '../components/CredentialsModal'
import { SquadFormModal } from '../components/SquadFormModal'
import { POSITIONS, type Credentials, type Member, type Position, type Squad } from '../types'

const POSITION_ORDER = Object.fromEntries(POSITIONS.map((p, i) => [p.value, i]))

export function SquadPage() {
  const squadId = Number(useParams().id)
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const [adding, setAdding] = useState(false)
  const [editing, setEditing] = useState(false)
  const [credentials, setCredentials] = useState<Credentials[] | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const isLeadership = Boolean(user?.permissions.is_hq_leadership)
  const manager = canManageSquad(user, squadId)

  const squadQuery = useQuery({
    queryKey: ['squad', squadId],
    queryFn: () => api<Squad>(`/org/squads/${squadId}/`),
  })
  const membersQuery = useQuery({
    queryKey: ['squad', squadId, 'members'],
    queryFn: () => api<Member[]>(`/org/squads/${squadId}/members/`),
  })

  const onError = (err: unknown) =>
    setActionError(err instanceof ApiError ? err.message : 'Не удалось выполнить действие')
  const refresh = () => {
    setActionError(null)
    queryClient.invalidateQueries({ queryKey: ['squad', squadId] })
    queryClient.invalidateQueries({ queryKey: ['squads'] })
  }

  const changePosition = useMutation({
    mutationFn: ({ id, position }: { id: number; position: Position }) =>
      api(`/org/memberships/${id}/`, { method: 'PATCH', body: { position } }),
    onSuccess: refresh,
    onError,
  })
  const exclude = useMutation({
    mutationFn: (id: number) => api(`/org/memberships/${id}/`, { method: 'DELETE' }),
    onSuccess: refresh,
    onError,
  })
  const resetPassword = useMutation({
    mutationFn: (m: Member) =>
      api<{ username: string; password: string }>(`/org/users/${m.user_id}/reset-password/`, {
        method: 'POST',
      }).then((r) => ({ ...r, full_name: m.full_name })),
    onSuccess: (c) => {
      refresh()
      setCredentials([c])
    },
    onError,
  })

  if (squadQuery.isPending) return <Loader />
  if (squadQuery.error) return <Alert color="red">Отряд не найден</Alert>
  const squad = squadQuery.data

  const members = [...(membersQuery.data ?? [])].sort(
    (a, b) =>
      POSITION_ORDER[a.position] - POSITION_ORDER[b.position] ||
      a.full_name.localeCompare(b.full_name, 'ru'),
  )

  return (
    <>
      <Anchor component={Link} to="/squads" size="sm">
        ← Все отряды
      </Anchor>
      <Group justify="space-between" mt="xs" mb="md" align="flex-start">
        <div>
          <Group gap="xs">
            <Title order={2}>{squad.name}</Title>
            {!squad.is_active && <Badge color="gray">расформирован</Badge>}
          </Group>
          <Text c="dimmed">
            {squad.direction_display}
            {squad.founded_year ? ` · с ${squad.founded_year} года` : ''}
          </Text>
          {squad.description && <Text mt="xs">{squad.description}</Text>}
        </div>
        {(manager || isLeadership) && (
          <Group gap="xs">
            {manager && <Button onClick={() => setAdding(true)}>Добавить бойца</Button>}
            {isLeadership && (
              <Button variant="default" onClick={() => setEditing(true)}>
                Редактировать
              </Button>
            )}
          </Group>
        )}
      </Group>

      {actionError && (
        <Alert color="red" mb="md" withCloseButton onClose={() => setActionError(null)}>
          {actionError}
        </Alert>
      )}

      <Title order={4} mb="xs">
        Состав · {members.length}
      </Title>
      {membersQuery.isPending && <Loader />}
      {membersQuery.data && members.length === 0 && <Text c="dimmed">В отряде пока никого нет.</Text>}
      {members.length > 0 && (
        <Table.ScrollContainer minWidth={manager ? 640 : 320}>
          <Table striped highlightOnHover verticalSpacing="xs">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>ФИО</Table.Th>
                <Table.Th>Должность</Table.Th>
                {manager && <Table.Th>Группа</Table.Th>}
                {manager && <Table.Th>Логин</Table.Th>}
                {manager && <Table.Th>Телефон</Table.Th>}
                {manager && <Table.Th w={40} />}
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {members.map((m) => {
                const isCommand = POSITIONS.find((p) => p.value === m.position)?.command
                const editable = manager && (isLeadership || !isCommand) && m.user_id !== user?.id
                return (
                  <Table.Tr key={m.id}>
                    <Table.Td>
                      <Stack gap={0}>
                        <Text size="sm">{m.full_name}</Text>
                        {manager && m.must_change_password && (
                          <Text size="xs" c="dimmed">
                            ещё не входил
                          </Text>
                        )}
                      </Stack>
                    </Table.Td>
                    <Table.Td>
                      {editable ? (
                        <Select
                          size="xs"
                          w={210}
                          data={POSITIONS.filter((p) => isLeadership || !p.command)}
                          value={m.position}
                          allowDeselect={false}
                          onChange={(v) =>
                            v && v !== m.position && changePosition.mutate({ id: m.id, position: v as Position })
                          }
                        />
                      ) : (
                        <Text size="sm">{m.position_display}</Text>
                      )}
                    </Table.Td>
                    {manager && <Table.Td>{m.study_group || '—'}</Table.Td>}
                    {manager && (
                      <Table.Td>
                        <Text size="sm" ff="monospace">
                          {m.username}
                        </Text>
                      </Table.Td>
                    )}
                    {manager && <Table.Td>{m.phone || '—'}</Table.Td>}
                    {manager && (
                      <Table.Td>
                        {editable && (
                          <Menu position="bottom-end">
                            <Menu.Target>
                              <ActionIcon variant="subtle" color="gray" aria-label="Действия">
                                ⋯
                              </ActionIcon>
                            </Menu.Target>
                            <Menu.Dropdown>
                              <Menu.Item onClick={() => resetPassword.mutate(m)}>Сбросить пароль</Menu.Item>
                              <Menu.Item
                                color="red"
                                onClick={() => {
                                  if (window.confirm(`Исключить ${m.full_name} из отряда?`)) exclude.mutate(m.id)
                                }}
                              >
                                Исключить из отряда
                              </Menu.Item>
                            </Menu.Dropdown>
                          </Menu>
                        )}
                      </Table.Td>
                    )}
                  </Table.Tr>
                )
              })}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}

      <AddMemberModal
        squadId={squadId}
        opened={adding}
        onClose={() => setAdding(false)}
        canAppointCommand={isLeadership}
        onCreated={(c) => setCredentials([c])}
      />
      <SquadFormModal squad={squad} opened={editing} onClose={() => setEditing(false)} />
      <CredentialsModal items={credentials} onClose={() => setCredentials(null)} />
    </>
  )
}
