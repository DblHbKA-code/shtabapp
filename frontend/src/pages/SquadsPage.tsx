import { Alert, Badge, Button, Card, Group, Loader, SimpleGrid, Text, Title } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useAuth } from '../auth'
import { SquadFormModal } from '../components/SquadFormModal'
import type { Paginated, Squad } from '../types'

export function SquadsPage() {
  const { user } = useAuth()
  const [creating, setCreating] = useState(false)
  const { data, isPending, error } = useQuery({
    queryKey: ['squads'],
    queryFn: () => api<Paginated<Squad>>('/org/squads/'),
  })

  return (
    <>
      <Group justify="space-between" mb="md">
        <Title order={2}>Отряды</Title>
        {user?.permissions.is_hq_leadership && (
          <Button onClick={() => setCreating(true)}>Новый отряд</Button>
        )}
      </Group>

      {isPending && <Loader />}
      {error && <Alert color="red">Не удалось загрузить отряды</Alert>}
      {data && data.results.length === 0 && (
        <Text c="dimmed">Отрядов пока нет.</Text>
      )}

      <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
        {data?.results.map((s) => (
          <Card
            key={s.id}
            component={Link}
            to={`/squads/${s.id}`}
            withBorder
            padding="lg"
            style={{ opacity: s.is_active ? 1 : 0.6 }}
          >
            <Group justify="space-between" wrap="nowrap" mb={4}>
              <Text fw={700} size="lg">
                {s.name}
              </Text>
              {!s.is_active && <Badge color="gray">расформирован</Badge>}
            </Group>
            <Text size="sm" c="dimmed">
              {s.direction_display}
            </Text>
            <Text size="sm" mt="sm">
              Бойцов: {s.members_count}
            </Text>
            <Text size="sm">Командир: {s.commander ?? '-'}</Text>
          </Card>
        ))}
      </SimpleGrid>

      <SquadFormModal squad={null} opened={creating} onClose={() => setCreating(false)} />
    </>
  )
}
