import { Badge, Card, Group, Text } from '@mantine/core'
import { Link } from 'react-router-dom'
import { formatRange } from '../format'
import { EVENT_STATUS_COLORS, type ShtabEvent } from '../types'

export function EventCard({ event }: { event: ShtabEvent }) {
  const seats =
    event.capacity != null
      ? `${event.participants_count} из ${event.capacity}`
      : String(event.participants_count)

  return (
    <Card withBorder padding="md" component={Link} to={`/events/${event.id}`}>
      <Group justify="space-between" align="flex-start" wrap="nowrap" gap="xs">
        <Text fw={600} lineClamp={2}>
          {event.title}
        </Text>
        {event.status !== 'published' && (
          <Badge color={EVENT_STATUS_COLORS[event.status]} variant="light" style={{ flexShrink: 0 }}>
            {event.status_display}
          </Badge>
        )}
      </Group>
      <Text size="sm" c="dimmed" mt={4}>
        {formatRange(event.starts_at, event.ends_at)}
      </Text>
      <Text size="sm" c="dimmed" lineClamp={1}>
        {event.location}
      </Text>
      <Group gap={6} mt="sm">
        <Badge variant="light" color="gray">
          {event.sphere_name}
        </Badge>
        <Badge variant="light" color={event.organizer_squad ? 'blue' : 'red'}>
          {event.organizer_name}
        </Badge>
        <Badge variant="outline" color="gray">
          Участников: {seats}
        </Badge>
        {event.report?.overdue && <Badge color="red">отчёт просрочен</Badge>}
        {event.my_participation && (
          <Badge color="green" variant="filled">
            {event.my_participation.attended ? 'Был' : 'Записан'}
          </Badge>
        )}
      </Group>
    </Card>
  )
}
