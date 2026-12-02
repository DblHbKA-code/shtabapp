import { Alert, Button, Group, Select, SimpleGrid, Stack, Tabs, Text, Title } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { EventCard } from '../components/EventCard'
import { Fab } from '../components/BottomBar'
import { ListSkeleton } from '../components/Skeletons'
import type { Paginated, ShtabEvent, Sphere } from '../types'

type Tab = 'upcoming' | 'past' | 'mine' | 'pending'

const QUERY: Record<Tab, string> = {
  upcoming: 'scope=upcoming',
  past: 'scope=past',
  mine: 'mine=1&scope=upcoming',
  pending: 'pending=1',
}

export function EventsPage() {
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const tab = (params.get('tab') as Tab) || 'upcoming'
  const sphere = params.get('sphere')

  const canCreate =
    Boolean(user?.permissions.can_create_hq_events) || (user?.permissions.commanded_squad_ids.length ?? 0) > 0
  const canReview = Boolean(user?.permissions.can_review_events)

  const spheres = useQuery({
    queryKey: ['spheres'],
    queryFn: () => api<Sphere[]>('/events/spheres/'),
    staleTime: Infinity,
  })
  const events = useQuery({
    queryKey: ['events', tab, sphere],
    queryFn: () =>
      api<Paginated<ShtabEvent>>(`/events/?${QUERY[tab]}${sphere ? `&sphere=${sphere}` : ''}`),
  })

  const setParam = (key: string, value: string | null) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }

  return (
    <>
      <Group justify="space-between" mb="md">
        <Title order={2}>Мероприятия</Title>
        {canCreate && (
          <Button component={Link} to="/events/new" visibleFrom="sm">
            Новое мероприятие
          </Button>
        )}
      </Group>

      <Tabs value={tab} onChange={(v) => setParam('tab', v === 'upcoming' ? null : v)} mb="md">
        <Tabs.List style={{ flexWrap: 'nowrap', overflowX: 'auto', overflowY: 'hidden', scrollbarWidth: 'none' }}>
          <Tabs.Tab value="upcoming">Предстоящие</Tabs.Tab>
          <Tabs.Tab value="mine">Мои</Tabs.Tab>
          <Tabs.Tab value="past">Прошедшие</Tabs.Tab>
          {canReview && <Tabs.Tab value="pending">На согласовании</Tabs.Tab>}
        </Tabs.List>
      </Tabs>

      <Select
        placeholder="Все сферы"
        data={(spheres.data ?? []).map((s) => ({ value: String(s.id), label: s.name }))}
        value={sphere}
        onChange={(v) => setParam('sphere', v)}
        clearable
        maw={260}
        mb="md"
      />

      {events.isPending && <ListSkeleton rows={3} height={110} />}
      {events.error && <Alert color="red">Не удалось загрузить мероприятия</Alert>}
      {events.data && events.data.results.length === 0 && (
        <Stack gap="xs" align="flex-start">
        <Text c="dimmed">
          {tab === 'mine'
            ? 'Вы пока никуда не записаны.'
            : tab === 'pending'
              ? 'Нет мероприятий, ожидающих согласования.'
              : 'Мероприятий нет.'}
        </Text>
        {tab === 'mine' && (
          <Button variant="light" onClick={() => setParam('tab', null)}>
            Посмотреть предстоящие
          </Button>
        )}
        {tab === 'upcoming' && canCreate && (
          <Button variant="light" component={Link} to="/events/new">
            Создать мероприятие
          </Button>
        )}
        </Stack>
      )}
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
        {events.data?.results.map((e) => <EventCard key={e.id} event={e} />)}
      </SimpleGrid>
      {canCreate && (
        <Fab>
          <Button component={Link} to="/events/new" size="md" radius="xl" style={{ boxShadow: 'var(--mantine-shadow-md)' }}>
            Новое мероприятие
          </Button>
        </Fab>
      )}
    </>
  )
}
