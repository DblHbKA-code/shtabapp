import {
  ActionIcon, Alert, Anchor, Avatar, Badge, Button, FileButton, Group, Menu, Select, Stack, Table, Text,
  Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { canManageSquad, useAuth } from '../auth'
import { CardList, ListCard } from '../components/CardList'
import { AddMemberModal } from '../components/AddMemberModal'
import { AdjustPointsModal } from '../components/AdjustPointsModal'
import { CredentialsModal } from '../components/CredentialsModal'
import { EditMemberModal } from '../components/EditMemberModal'
import { TransferModal } from '../components/TransferModal'
import { SemestersSection } from '../components/SemestersSection'
import { SquadFormModal } from '../components/SquadFormModal'
import { PageSkeleton, ListSkeleton } from '../components/Skeletons'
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
  const [adjusting, setAdjusting] = useState(false)
  const [editingMember, setEditingMember] = useState<Member | null>(null)
  const [transferring, setTransferring] = useState<Member | null>(null)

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

  const uploadEmblem = useMutation({
    mutationFn: (file: File) => {
      const body = new FormData()
      body.append('image', file)
      return api(`/org/squads/${squadId}/emblem/`, { method: 'POST', body })
    },
    onSuccess: () => {
      refresh()
      queryClient.invalidateQueries({ queryKey: ['profile'] })
    },
    onError,
  })

  if (squadQuery.isPending) return <PageSkeleton rows={3} height={90} />
  if (squadQuery.error) return <Alert color="red">Отряд не найден</Alert>
  const squad = squadQuery.data

  const memberMenu = (m: Member) => (
    <Menu position="bottom-end">
      <Menu.Target>
        <ActionIcon variant="subtle" color="gray" size={44} aria-label={`Действия: ${m.full_name}`}>
          ⋯
        </ActionIcon>
      </Menu.Target>
      <Menu.Dropdown>
        <Menu.Item onClick={() => setEditingMember(m)}>Изменить анкету</Menu.Item>
        {isLeadership && <Menu.Item onClick={() => setTransferring(m)}>Перевести в другой отряд</Menu.Item>}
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
  )

  const members = [...(membersQuery.data ?? [])].sort(
    (a, b) =>
      POSITION_ORDER[a.position] - POSITION_ORDER[b.position] ||
      a.full_name.localeCompare(b.full_name, 'ru'),
  )

  return (
    <>
      <Anchor component={Link} to="/squads" size="sm" className="tap-link">
        ← Все отряды
      </Anchor>
      <Group justify="space-between" mt="xs" mb="md" align="flex-start">
        <Group align="flex-start" wrap="nowrap">
          <Avatar src={squad.emblem} size={64} radius="xl" color="red">
            {squad.name.slice(0, 2)}
          </Avatar>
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
        </Group>
        {(manager || isLeadership) && (
          <Group gap="xs" className="action-grid">
            {manager && <Button onClick={() => setAdding(true)}>Добавить бойца</Button>}
            {manager && (
              <FileButton onChange={(f) => f && uploadEmblem.mutate(f)} accept="image/png,image/jpeg,image/webp">
                {(props) => (
                  <Button variant="light" loading={uploadEmblem.isPending} {...props}>
                    {squad.emblem ? 'Сменить эмблему' : 'Загрузить эмблему'}
                  </Button>
                )}
              </FileButton>
            )}
            {isLeadership && (
              <Button variant="light" onClick={() => setAdjusting(true)}>
                Баллы отряду
              </Button>
            )}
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
      {membersQuery.isPending && <ListSkeleton rows={4} height={72} />}
      {membersQuery.data && members.length === 0 && <Text c="dimmed">В отряде пока никого нет.</Text>}
      {members.length > 0 && (
        <CardList>
          {members.map((m) => {
            const isCommand = POSITIONS.find((p) => p.value === m.position)?.command
            const editable = manager && (isLeadership || !isCommand) && m.user_id !== user?.id
            return (
              <ListCard key={m.id}>
                <Group justify="space-between" wrap="nowrap" align="flex-start" gap="xs">
                  <div style={{ minWidth: 0 }}>
                    <Anchor component={Link} to={`/fighters/${m.user_id}`} fw={600} className="tap-link">
                      {m.full_name}
                    </Anchor>
                    {/* у редактируемого должность видна в Select ниже, текстом не дублируем */}
                    {(!editable || (manager && m.must_change_password)) && (
                      <Text size="sm" c="dimmed">
                        {editable ? '' : m.position_display}
                        {manager && m.must_change_password ? `${editable ? '' : ' · '}ещё не входил` : ''}
                      </Text>
                    )}
                    {manager && (
                      <Text size="sm" c="dimmed">
                        {[m.study_group, m.phone].filter(Boolean).join(' · ')}
                      </Text>
                    )}
                    {manager && m.username && (
                      <Text size="sm" ff="monospace">
                        {m.username}
                      </Text>
                    )}
                  </div>
                  {editable && memberMenu(m)}
                </Group>
                {editable && (
                  <Select
                    mt="xs"
                    aria-label={`Должность: ${m.full_name}`}
                    data={POSITIONS.filter((p) => isLeadership || !p.command)}
                    value={m.position}
                    allowDeselect={false}
                    onChange={(v) =>
                      v && v !== m.position && changePosition.mutate({ id: m.id, position: v as Position })
                    }
                  />
                )}
              </ListCard>
            )
          })}
        </CardList>
      )}
      {members.length > 0 && (
        <Table.ScrollContainer minWidth={manager ? 640 : 320} visibleFrom="sm">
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
                        <Anchor component={Link} to={`/fighters/${m.user_id}`} size="sm">
                          {m.full_name}
                        </Anchor>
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
                    {manager && <Table.Td>{m.study_group || '-'}</Table.Td>}
                    {manager && (
                      <Table.Td>
                        <Text size="sm" ff="monospace">
                          {m.username}
                        </Text>
                      </Table.Td>
                    )}
                    {manager && <Table.Td>{m.phone || '-'}</Table.Td>}
                    {manager && (
                      <Table.Td>
                        {editable && memberMenu(m)}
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
      <SemestersSection squadId={squadId} members={members} canManage={manager} />

      <SquadFormModal squad={squad} opened={editing} onClose={() => setEditing(false)} />
      {isLeadership && (
        <AdjustPointsModal
          target={{ squad: squad.id, name: `отряд «${squad.name}»` }}
          opened={adjusting}
          onClose={() => setAdjusting(false)}
          onDone={() => queryClient.invalidateQueries({ queryKey: ['rating'] })}
        />
      )}
      <EditMemberModal member={editingMember} onClose={() => setEditingMember(null)} />
      <TransferModal member={transferring} currentSquadId={squadId} onClose={() => setTransferring(null)} />
      <CredentialsModal items={credentials} onClose={() => setCredentials(null)} />
    </>
  )
}
