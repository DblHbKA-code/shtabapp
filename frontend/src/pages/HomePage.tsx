import { Card, SimpleGrid, Text, Title } from '@mantine/core'
import { useAuth } from '../auth'

const SECTIONS = [
  { title: 'Мероприятия', text: 'Календарь, запись, задачи и отметка присутствия', stage: 2 },
  { title: 'Отряды', text: 'Структура Штаба, составы отрядов и должности', stage: 1 },
  { title: 'Отчёты', text: 'Отчёты по мероприятиям, сводки и выгрузки', stage: 3 },
  { title: 'Бойцовка', text: 'Значки, баллы, рейтинги и магазин наград', stage: 4 },
]

export function HomePage() {
  const { user } = useAuth()

  return (
    <>
      <Title order={2} mb="xs">
        Привет, {user?.first_name || user?.username}!
      </Title>
      <Text c="dimmed" mb="lg">
        Разделы появятся по мере разработки.
      </Text>
      <SimpleGrid cols={{ base: 1, sm: 2 }}>
        {SECTIONS.map((s) => (
          <Card key={s.title} withBorder radius="md" padding="lg">
            <Text fw={600}>{s.title}</Text>
            <Text size="sm" c="dimmed">
              {s.text}
            </Text>
            <Text size="xs" c="dimmed" mt="sm">
              Этап {s.stage}
            </Text>
          </Card>
        ))}
      </SimpleGrid>
    </>
  )
}
