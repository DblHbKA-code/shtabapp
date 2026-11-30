import { Alert, Button, Group, Loader, Select, SimpleGrid, Tabs, Text, Title } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { EventCard } from '../components/EventCard'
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
          <Button component={Link} to="/events/new">
            Новое мероприятие
          </Button>
        )}
      </Group>

      <Tabs value={tab} onChange={(v) => setParam('tab', v === 'upcoming' ? null : v)} mb="md">
        <Tabs.List>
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

      {events.isPending && <Loader />}
      {events.error && <Alert color="red">Не удалось загрузить мероприятия</Alert>}
      {events.data && events.data.results.length === 0 && (
        <Text c="dimmed">
          {tab === 'mine'
            ? 'Вы пока никуда не записаны.'
            : tab === 'pending'
              ? 'Нет мероприятий, ожидающих согласования.'
              : 'Мероприятий нет.'}
        </Text>
      )}
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
        {events.data?.results.map((e) => <EventCard key={e.id} event={e} />)}
      </SimpleGrid>
    </>
  )
}
