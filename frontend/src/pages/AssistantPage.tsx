import { Alert, Avatar, Button, Group, Paper, Skeleton, Stack, Text, Title } from '@mantine/core'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ASSISTANT_AVATAR, ASSISTANT_NAME, useAssistant, type AssistantLink } from '../components/assistant'

/** Реплика Помощника: слева аватар, ниже текста кнопки-ссылки. */
function Says({ text, links = [] }: { text: string; links?: AssistantLink[] }) {
  return (
    <Group wrap="nowrap" align="flex-start" gap="xs">
      <Avatar src={ASSISTANT_AVATAR} size={36} radius="xl" />
      <Paper withBorder p="sm" radius="md" style={{ minWidth: 0, maxWidth: 420 }}>
        <Stack gap={8} align="flex-start">
          <Text size="sm">{text}</Text>
          {links.map((l) => (
            <Button key={`${l.to}-${l.label}`} component={Link} to={l.to} size="xs" variant="light">
              {l.label}
            </Button>
          ))}
        </Stack>
      </Paper>
    </Group>
  )
}

function Asked({ children }: { children: ReactNode }) {
  return (
    <Paper bg="red.8" c="white" p="sm" radius="md" style={{ alignSelf: 'flex-end', maxWidth: '85%' }}>
      <Text size="sm">{children}</Text>
    </Paper>
  )
}

export function AssistantPage() {
  const { data, error } = useAssistant()
  const [asked, setAsked] = useState<string[]>([])
  const end = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (asked.length) end.current?.scrollIntoView({ block: 'end' })
  }, [asked])

  return (
    <Stack maw={640}>
      <Title order={2}>{ASSISTANT_NAME}</Title>
      {error && <Alert color="red">Помощник не отвечает. Проверь связь и открой страницу заново.</Alert>}
      {!data && !error && <Skeleton h={120} radius="md" />}
      {data && (
        <>
          <Says text={data.greeting} />
          {data.hints.map((h) => (
            <Says key={h.text} text={h.text} links={[h]} />
          ))}
          {asked.map((key, i) => {
            const topic = data.topics.find((t) => t.key === key)
            if (!topic) return null
            return (
              <Stack key={i} gap="md">
                <Asked>{topic.label}</Asked>
                <Says text={topic.reply} links={topic.links} />
              </Stack>
            )
          })}
          <Group gap="xs" mt="xs">
            {data.topics.map((t) => (
              <Button key={t.key} variant="default" onClick={() => setAsked((a) => [...a, t.key])}>
                {t.label}
              </Button>
            ))}
          </Group>
          {/* запас снизу, чтобы после ответа кнопки не прятались под нижней навигацией */}
          <div ref={end} style={{ scrollMarginBottom: 'calc(96px + env(safe-area-inset-bottom))' }} />
        </>
      )}
    </Stack>
  )
}
