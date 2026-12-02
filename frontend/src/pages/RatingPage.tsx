import { Alert, Anchor, Avatar, Group, SegmentedControl, Select, Table, Tabs, Text, Title } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { CardList, ListCard } from '../components/CardList'
import { Nick } from '../components/Nick'
import { ListSkeleton } from '../components/Skeletons'
import type { FighterRow, Paginated, Squad, SquadRow } from '../types'

const MEDALS = ['🥇', '🥈', '🥉']
const place = (rank: number) => (rank <= 3 ? MEDALS[rank - 1] : rank)

export function RatingPage() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const tab = params.get('tab') ?? 'fighters'
  const period = params.get('period') ?? 'season'
  const squad = params.get('squad')

  const setParam = (key: string, value: string | null) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }

  const squads = useQuery({ queryKey: ['squads'], queryFn: () => api<Paginated<Squad>>('/org/squads/') })
  const fighters = useQuery({
    queryKey: ['rating', 'fighters', period, squad],
    queryFn: () =>
      api<{ season: string; results: FighterRow[] }>(
        `/game/rating/fighters/?period=${period}${squad ? `&squad=${squad}` : ''}`,
      ),
    enabled: tab === 'fighters',
  })
  const squadRating = useQuery({
    queryKey: ['rating', 'squads', period],
    queryFn: () => api<{ season: string; results: SquadRow[] }>(`/game/rating/squads/?period=${period}`),
    enabled: tab === 'squads',
  })
  const season = fighters.data?.season ?? squadRating.data?.season ?? ''

  return (
    <>
      <Title order={2} mb="md">
        Рейтинг
      </Title>
      <Tabs value={tab} onChange={(v) => setParam('tab', v === 'fighters' ? null : v)} mb="md">
        <Tabs.List>
          <Tabs.Tab value="fighters">Бойцы</Tabs.Tab>
          <Tabs.Tab value="squads">Отряды</Tabs.Tab>
        </Tabs.List>
      </Tabs>
      <Group mb="md" align="flex-end">
        <SegmentedControl
          value={period}
          onChange={(v) => setParam('period', v === 'season' ? null : v)}
          data={[
            { value: 'season', label: `Сезон ${season}` },
            { value: 'all', label: 'Всё время' },
          ]}
        />
        {tab === 'fighters' && (
          <Select
            placeholder="Все отряды"
            data={(squads.data?.results ?? []).filter((s) => s.is_active).map((s) => ({ value: String(s.id), label: s.name }))}
            value={squad}
            onChange={(v) => setParam('squad', v)}
            clearable
            w={220}
          />
        )}
      </Group>

      {tab === 'fighters' ? (
        <>
          {fighters.isPending && <ListSkeleton rows={6} height={72} />}
          {fighters.error && <Alert color="red">Не удалось загрузить рейтинг</Alert>}
          {fighters.data && (
            <CardList>
              {fighters.data.results.map((r) => (
                <ListCard key={r.user_id} bg={r.user_id === user?.id ? 'var(--mantine-color-red-light)' : undefined}>
                  <Group wrap="nowrap" gap="sm" align="center">
                    <Text fw={700} w={32} ta="center">
                      {place(r.rank)}
                    </Text>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <Anchor component={Link} to={`/fighters/${r.user_id}`} size="sm" underline="hover" className="tap-link">
                        <Nick name={r.full_name} nick={r.nick} />
                      </Anchor>
                      <Text size="xs" c="dimmed">
                        {r.position_display} · {r.squad_name}
                      </Text>
                      <Text size="xs" c="dimmed">
                        Мероприятий: {r.attended}
                      </Text>
                    </div>
                    <Text fw={700}>{r.points}</Text>
                  </Group>
                </ListCard>
              ))}
            </CardList>
          )}
          {fighters.data && (
            <Table.ScrollContainer minWidth={420} visibleFrom="sm">
              <Table striped highlightOnHover verticalSpacing={6}>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th w={50}>#</Table.Th>
                    <Table.Th>Боец</Table.Th>
                    <Table.Th>Отряд</Table.Th>
                    <Table.Th ta="right">Мероприятий</Table.Th>
                    <Table.Th ta="right">Баллы</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {fighters.data.results.map((r) => (
                    <Table.Tr key={r.user_id} bg={r.user_id === user?.id ? 'var(--mantine-color-red-light)' : undefined}>
                      <Table.Td fw={700}>{place(r.rank)}</Table.Td>
                      <Table.Td>
                        <Anchor component={Link} to={`/fighters/${r.user_id}`} size="sm" underline="hover">
                          <Nick name={r.full_name} nick={r.nick} />
                        </Anchor>
                        <Text size="xs" c="dimmed">
                          {r.position_display}
                          {r.nick.title ? ` · ${r.nick.title}` : ''}
                        </Text>
                      </Table.Td>
                      <Table.Td>{r.squad_name}</Table.Td>
                      <Table.Td ta="right">{r.attended}</Table.Td>
                      <Table.Td ta="right" fw={700}>
                        {r.points}
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>
          )}
        </>
      ) : (
        <>
          {squadRating.isPending && <ListSkeleton rows={5} height={72} />}
          {squadRating.error && <Alert color="red">Не удалось загрузить рейтинг</Alert>}
          {squadRating.data && (
            <CardList>
              {squadRating.data.results.map((r) => (
                <ListCard key={r.squad_id}>
                  <Group wrap="nowrap" gap="sm" align="center">
                    <Text fw={700} w={32} ta="center">
                      {place(r.rank)}
                    </Text>
                    <Avatar src={r.emblem} size="md" color="red">
                      {r.name.slice(0, 2)}
                    </Avatar>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <Anchor component={Link} to={`/squads/${r.squad_id}`} size="sm" className="tap-link">
                        {r.name}
                      </Anchor>
                      <Text size="xs" c="dimmed">
                        {r.direction_display} · бойцов {r.members} · на бойца {r.per_member}
                      </Text>
                    </div>
                    <Text fw={700}>{r.points}</Text>
                  </Group>
                </ListCard>
              ))}
            </CardList>
          )}
          {squadRating.data && (
            <Table.ScrollContainer minWidth={420} visibleFrom="sm">
              <Table striped highlightOnHover verticalSpacing={6}>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th w={50}>#</Table.Th>
                    <Table.Th>Отряд</Table.Th>
                    <Table.Th ta="right">Бойцов</Table.Th>
                    <Table.Th ta="right">На бойца</Table.Th>
                    <Table.Th ta="right">Баллы</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {squadRating.data.results.map((r) => (
                    <Table.Tr key={r.squad_id}>
                      <Table.Td fw={700}>{place(r.rank)}</Table.Td>
                      <Table.Td>
                        <Group gap="xs" wrap="nowrap">
                          <Avatar src={r.emblem} size="sm" color="red">
                            {r.name.slice(0, 2)}
                          </Avatar>
                          <div>
                            <Anchor component={Link} to={`/squads/${r.squad_id}`} size="sm">
                              {r.name}
                            </Anchor>
                            <Text size="xs" c="dimmed">
                              {r.direction_display}
                            </Text>
                          </div>
                        </Group>
                      </Table.Td>
                      <Table.Td ta="right">{r.members}</Table.Td>
                      <Table.Td ta="right">{r.per_member}</Table.Td>
                      <Table.Td ta="right" fw={700}>
                        {r.points}
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Table.ScrollContainer>
          )}
          <Text size="xs" c="dimmed" mt="xs">
            Баллы отряда - баллы его бойцов за мероприятия плюс начисления Штаба. «На бойца» помогает сравнивать
            большие и маленькие отряды.
          </Text>
        </>
      )}
    </>
  )
}
