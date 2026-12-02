import { ActionIcon, Button, Divider, Group, Indicator, Popover, ScrollArea, Stack, Switch, Text, UnstyledButton } from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { formatDateTime } from '../format'
import { disablePush, enablePush, pushState, type PushState } from '../push'

interface NotificationItem {
  id: number
  kind: string
  title: string
  body: string
  url: string
  created_at: string
  read: boolean
}

const PUSH_HINT: Record<PushState, string> = {
  unsupported: 'Этот браузер не поддерживает push. На iPhone сначала добавьте приложение на экран «Домой».',
  disabled: 'Push ещё не настроен на сервере.',
  denied: 'Уведомления запрещены в настройках браузера.',
  off: 'Получать уведомления на это устройство',
  on: 'Уведомления на это устройство включены',
}

/** Колокольчик в шапке: лента уведомлений и включение push на устройстве. */
export function NotificationBell() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [opened, setOpened] = useState(false)

  const list = useQuery({
    queryKey: ['notifications'],
    queryFn: () => api<{ unread: number; results: NotificationItem[] }>('/notifications/'),
    refetchInterval: 60_000,
    refetchOnWindowFocus: true,
  })
  const push = useQuery({ queryKey: ['push-state'], queryFn: pushState, enabled: opened, staleTime: Infinity })

  const markRead = useMutation({
    mutationFn: (ids?: number[]) => api('/notifications/read/', { method: 'POST', body: ids ? { ids } : {} }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })
  const togglePush = useMutation({
    mutationFn: (on: boolean) => (on ? enablePush() : disablePush()),
    onSuccess: (state) => queryClient.setQueryData(['push-state'], state),
  })

  const unread = list.data?.unread ?? 0
  const items = list.data?.results ?? []

  function open(item: NotificationItem) {
    if (!item.read) markRead.mutate([item.id])
    setOpened(false)
    if (item.url) navigate(item.url)
  }

  return (
    <Popover opened={opened} onChange={setOpened} position="bottom-end" width="min(340px, calc(100vw - 16px))" shadow="md">
      <Popover.Target>
        <Indicator label={unread > 9 ? '9+' : unread} size={16} disabled={unread === 0} color="red" offset={4}>
          <ActionIcon variant="subtle" color="gray" size={44} aria-label={`Уведомления, непрочитанных: ${unread}`}
            onClick={() => setOpened((o) => !o)}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
              <path d="M13.7 21a2 2 0 0 1-3.4 0" />
            </svg>
          </ActionIcon>
        </Indicator>
      </Popover.Target>
      <Popover.Dropdown p={0}>
        <Group justify="space-between" px="sm" py="xs">
          <Text fw={600}>Уведомления</Text>
          {unread > 0 && (
            <Button size="compact-xs" variant="subtle" onClick={() => markRead.mutate(undefined)}>
              Прочитать все
            </Button>
          )}
        </Group>
        <Divider />
        <ScrollArea.Autosize mah={360}>
          {items.length === 0 && (
            <Text size="sm" c="dimmed" p="sm">
              Пока пусто.
            </Text>
          )}
          <Stack gap={0}>
            {items.map((n) => (
              <UnstyledButton key={n.id} onClick={() => open(n)} px="sm" py={8}
                style={{ background: n.read ? undefined : 'var(--mantine-color-red-light)' }}>
                <Text size="sm" fw={n.read ? 400 : 600}>
                  {n.title}
                </Text>
                {n.body && (
                  <Text size="xs" c="dimmed" lineClamp={2}>
                    {n.body}
                  </Text>
                )}
                <Text size="xs" c="dimmed">
                  {formatDateTime(n.created_at)}
                </Text>
              </UnstyledButton>
            ))}
          </Stack>
        </ScrollArea.Autosize>
        <Divider />
        <Stack gap={4} p="sm">
          <Switch
            size="sm"
            label="Push на это устройство"
            checked={push.data === 'on'}
            disabled={!push.data || ['unsupported', 'disabled', 'denied'].includes(push.data) || togglePush.isPending}
            onChange={(e) => togglePush.mutate(e.currentTarget.checked)}
          />
          {push.data && (
            <Text size="xs" c="dimmed">
              {PUSH_HINT[push.data]}
            </Text>
          )}
        </Stack>
      </Popover.Dropdown>
    </Popover>
  )
}
