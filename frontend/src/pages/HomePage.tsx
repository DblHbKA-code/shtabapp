import { Badge, Card, Group, SimpleGrid, Text, Title } from '@mantine/core'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth'

const SECTIONS = [
  { title: 'Отряды', text: 'Структура Штаба, составы отрядов и должности', to: '/squads' },
  { title: 'Штаб', text: 'Руководство, руководители направлений и специалисты', to: '/hq' },
  { title: 'Мероприятия', text: 'Календарь, запись, задачи и отметка присутствия', stage: 2 },
  { title: 'Отчёты', text: 'Отчёты по мероприятиям, сводки и выгрузки', stage: 3 },
  { title: 'Бойцовка', text: 'Значки, баллы, рейтинги и магазин наград', stage: 4 },
]

export function HomePage() {
  const { user } = useAuth()

  return (
    <>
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
      <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
        {SECTIONS.map((s) => {
          const content = (
            <>
              <Text fw={600}>{s.title}</Text>
              <Text size="sm" c="dimmed">
                {s.text}
              </Text>
              {s.stage && (
                <Text size="xs" c="dimmed" mt="sm">
                  Появится на этапе {s.stage}
                </Text>
              )}
            </>
          )
          return s.to ? (
            <Card key={s.title} withBorder padding="lg" component={Link} to={s.to}>
              {content}
            </Card>
          ) : (
            <Card key={s.title} withBorder padding="lg" style={{ opacity: 0.6 }}>
              {content}
            </Card>
          )
        })}
      </SimpleGrid>
    </>
  )
}
