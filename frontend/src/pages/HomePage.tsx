import { Anchor, Badge, Box, Button, Card, Group, SimpleGrid, Stack, Text, Title } from '@mantine/core'
import { AssistantHint } from '../components/assistant'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { EventCard } from '../components/EventCard'
import { InstallBanner } from '../components/InstallBanner'
import { ListSkeleton } from '../components/Skeletons'
import { formatDate } from '../format'
import type { EventTask, Paginated, ReportRow, ShtabEvent } from '../types'

export function HomePage() {
  const { user } = useAuth()

  const myEvents = useQuery({
    queryKey: ['events', 'mine', 'home'],
    queryFn: () => api<Paginated<ShtabEvent>>('/events/?mine=1&scope=upcoming'),
  })
  const upcoming = useQuery({
    queryKey: ['events', 'upcoming', 'home'],
    queryFn: () => api<Paginated<ShtabEvent>>('/events/?scope=upcoming&status=published'),
  })
  const tasks = useQuery({
    queryKey: ['my-tasks'],
    queryFn: () => api<EventTask[]>('/events/tasks/mine/'),
  })
  const pending = useQuery({
    queryKey: ['events', 'pending', 'home'],
    queryFn: () => api<Paginated<ShtabEvent>>('/events/?pending=1'),
    enabled: Boolean(user?.permissions.can_review_events),
  })

  const canReports = Boolean(user?.permissions.is_hq_staff || user?.permissions.commanded_squad_ids.length)
  const overdueReports = useQuery({
    queryKey: ['reports', 'list', 'home-overdue'],
    queryFn: () => api<ReportRow[]>('/reports/?state=overdue'),
    enabled: canReports,
  })
  const submittedReports = useQuery({
    queryKey: ['reports', 'list', 'home-submitted'],
    queryFn: () => api<ReportRow[]>('/reports/?state=submitted'),
    enabled: Boolean(user?.permissions.can_review_events),
  })

  const mine = myEvents.data?.results ?? []
  const mineIds = new Set(mine.map((e) => e.id))
  const others = (upcoming.data?.results ?? []).filter((e) => !mineIds.has(e.id)).slice(0, 6)

  return (
    <>
      <InstallBanner />
      <Title order={2} mb={4}>
        Привет, {user?.first_name || user?.username}!
      </Title>
      <Group gap="xs" mb="lg">
        {user?.membership && (
          <Badge variant="light" size="lg">
            {user.membership.position_display} · {user.membership.squad_name}
          </Badge>
        )}
        {user?.hq_positions.map((p) => (
          <Badge key={p.id} variant="light" color="grape" size="lg">
            {p.role_display}
            {p.direction ? ` · ${p.direction}` : ''}
          </Badge>
        ))}
      </Group>

      <Box mb="lg">
        <AssistantHint />
      </Box>

      {(pending.data?.count ?? 0) > 0 && (
        <Card withBorder mb="lg" component={Link} to="/events?tab=pending" bg="var(--mantine-color-yellow-light)">
          <Text fw={600}>Ждут согласования: {pending.data!.count}</Text>
          <Text size="sm" c="dimmed">
            Отряды предложили мероприятия - посмотрите и согласуйте.
          </Text>
        </Card>
      )}

      {(overdueReports.data?.length ?? 0) > 0 && (
        <Card withBorder mb="lg" component={Link} to="/reports?tab=reports&state=overdue" bg="var(--mantine-color-red-light)">
          <Text fw={600}>Просрочено отчётов: {overdueReports.data!.length}</Text>
          <Text size="sm" c="dimmed">
            Отчёт сдаётся в течение 3 дней после мероприятия.
          </Text>
        </Card>
      )}
      {(submittedReports.data?.length ?? 0) > 0 && (
        <Card withBorder mb="lg" component={Link} to="/reports?tab=reports&state=submitted" bg="var(--mantine-color-yellow-light)">
          <Text fw={600}>Отчётов на проверке: {submittedReports.data!.length}</Text>
          <Text size="sm" c="dimmed">
            Примите или верните на доработку.
          </Text>
        </Card>
      )}

      {(tasks.data?.length ?? 0) > 0 && (
        <>
          <Title order={4} mb="xs">
            Мои задачи
          </Title>
          <Stack gap={6} mb="lg">
            {tasks.data!.map((t) => (
              <Card key={t.id} withBorder padding="sm" component={Link} to={`/events/${t.event}`}>
                <Text size="sm" fw={500}>
                  {t.title}
                </Text>
                <Text size="xs" c="dimmed">
                  {t.event_title} · {t.status_display}
                  {t.due_date ? ` · до ${formatDate(t.due_date)}` : ''}
                </Text>
              </Card>
            ))}
          </Stack>
        </>
      )}

      <Title order={4} mb="xs">
        Куда я записан
      </Title>
      {myEvents.isPending ? (
        <ListSkeleton rows={2} height={110} />
      ) : mine.length === 0 ? (
        <Stack gap="xs" align="flex-start" mb="lg">
          <Text c="dimmed">Вы пока никуда не записаны.</Text>
          <Button variant="light" component={Link} to="/events">
            Посмотреть мероприятия
          </Button>
        </Stack>
      ) : (
        <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} mb="lg">
          {mine.map((e) => (
            <EventCard key={e.id} event={e} />
          ))}
        </SimpleGrid>
      )}

      {upcoming.isPending && <ListSkeleton rows={2} height={110} />}
      {others.length > 0 && (
        <>
          <Group justify="space-between" mb="xs">
            <Title order={4}>Ближайшие мероприятия</Title>
            <Anchor component={Link} to="/events" size="sm" className="tap-link">
              Все
            </Anchor>
          </Group>
          <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
            {others.map((e) => (
              <EventCard key={e.id} event={e} />
            ))}
          </SimpleGrid>
        </>
      )}
    </>
  )
}
