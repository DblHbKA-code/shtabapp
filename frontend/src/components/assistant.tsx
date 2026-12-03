import { ActionIcon, Avatar, Button, Card, Group, Stack, Text } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../api'

export const ASSISTANT_NAME = 'Помощник Штаба'
export const ASSISTANT_AVATAR = '/assistant.webp'

export interface AssistantLink {
  label: string
  to: string
}

export interface AssistantData {
  greeting: string
  hints: (AssistantLink & { text: string })[]
  topics: { key: string; label: string; reply: string; links: AssistantLink[] }[]
}

export const useAssistant = () =>
  useQuery({ queryKey: ['assistant'], queryFn: () => api<AssistantData>('/assistant/'), staleTime: 30_000 })

/** Слон в шапке рядом с колокольчиком: всегда под рукой и ничего не перекрывает. */
export function AssistantButton() {
  return (
    <ActionIcon component={Link} to="/assistant" variant="subtle" color="gray" size={44} radius="xl"
      aria-label={ASSISTANT_NAME}>
      <Avatar src={ASSISTANT_AVATAR} size={34} radius="xl" style={{ border: '2px solid var(--mantine-color-red-8)' }} />
    </ActionIcon>
  )
}

/** Свежая подсказка Помощника на главной. */
export function AssistantHint() {
  const { data } = useAssistant()
  const hint = data?.hints[0]
  if (!hint) return null
  return (
    <Card withBorder>
      <Group wrap="nowrap" align="flex-start">
        <Avatar src={ASSISTANT_AVATAR} size={48} radius="xl" />
        <Stack gap={8} style={{ flex: 1, minWidth: 0 }}>
          <Text size="sm">{hint.text}</Text>
          <Group gap="xs">
            <Button component={Link} to={hint.to} size="xs">
              {hint.label}
            </Button>
            <Button component={Link} to="/assistant" size="xs" variant="default">
              Что ещё?
            </Button>
          </Group>
        </Stack>
      </Group>
    </Card>
  )
}
