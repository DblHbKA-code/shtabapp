import { Avatar, Box, Button, Card, Group, Stack, Text, UnstyledButton } from '@mantine/core'
import { useQuery } from '@tanstack/react-query'
import { Link, useLocation } from 'react-router-dom'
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

/** Круглый слон в правом нижнем углу всех экранов. Там, где внизу своя кнопка или панель, встаёт выше неё. */
export function AssistantFab() {
  const { pathname } = useLocation()
  if (pathname === '/assistant') return null
  const raised = pathname.startsWith('/events')
  const nav = 'calc(56px + env(safe-area-inset-bottom))'
  return (
    <>
      {/* пустое место, чтобы слон не закрывал конец страницы */}
      <Box h={64} aria-hidden="true" />
      <Box
        pos="fixed"
        right={16}
        bottom={{ base: `calc(${nav} + ${raised ? 88 : 12}px)`, sm: 24 }}
        style={{ zIndex: 140 }}
      >
        <UnstyledButton component={Link} to="/assistant" aria-label={ASSISTANT_NAME} display="block">
          <Avatar
            src={ASSISTANT_AVATAR}
            size={56}
            radius="xl"
            style={{ border: '2px solid var(--mantine-color-red-8)', boxShadow: 'var(--mantine-shadow-md)' }}
          />
        </UnstyledButton>
      </Box>
    </>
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
