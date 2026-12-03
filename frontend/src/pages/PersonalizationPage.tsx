import {
  Alert, Badge, Button, Card, Checkbox, Group, Paper, SimpleGrid, Stack, Tabs, Text, Title,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api, ApiError } from '../api'
import { BadgeIcon } from '../components/BadgeIcon'
import { Jacket } from '../components/Jacket'
import { useIsMobile } from '../components/MobileModal'
import { Nick } from '../components/Nick'
import { PageSkeleton } from '../components/Skeletons'
import { BACKGROUNDS, FRAMES, profileCardStyle, RAINBOW_TEXT } from '../lookStyles'
import type { CosmeticItem, PersonalizationState, Profile } from '../types'

const SECTIONS: { kind: string; title: string; hint?: string }[] = [
  { kind: 'jacket_color', title: 'Цвет бойцовки' },
  { kind: 'wear', title: 'Вид куртки' },
  { kind: 'nick_color', title: 'Цвет имени' },
  { kind: 'prefix', title: 'Префикс' },
  { kind: 'suffix', title: 'Суффикс' },
  { kind: 'title', title: 'Статус под именем' },
  { kind: 'background', title: 'Фон профиля' },
  { kind: 'frame', title: 'Рамка профиля' },
  { kind: 'badge_slots', title: 'Места для значков', hint: 'Сколько значков мероприятий помещается на куртке.' },
]

/** Категории оформления: на телефоне показываются вкладками, на десктопе все подряд. */
const GROUPS = [
  { value: 'jacket', label: 'Куртка', kinds: ['jacket_color', 'wear', 'badge_slots'] },
  { value: 'name', label: 'Имя', kinds: ['nick_color', 'prefix', 'suffix', 'title'] },
  { value: 'profile', label: 'Профиль', kinds: ['background', 'frame'] },
]

/** Маленький образец элемента: цвет, фон, рамка или текст. */
function Swatch({ item }: { item: CosmeticItem }) {
  const box = { width: 34, height: 34, borderRadius: 8, flexShrink: 0 } as const
  if (item.kind === 'jacket_color' || item.kind === 'nick_color') {
    const fill = item.value === 'rainbow' ? RAINBOW_TEXT.background : item.value
    return <div style={{ ...box, background: fill, border: '1px solid rgba(0,0,0,.2)' }} />
  }
  if (item.kind === 'background') {
    return <div style={{ ...box, background: BACKGROUNDS[item.value] ?? '#ccc', border: '1px solid rgba(0,0,0,.2)' }} />
  }
  if (item.kind === 'frame') {
    return <div style={{ ...box, border: `4px solid ${FRAMES[item.value] === 'transparent' ? '#ddd' : FRAMES[item.value]}` }} />
  }
  return (
    <div style={{ ...box, display: 'grid', placeItems: 'center', background: 'var(--mantine-color-default-hover)' }}>
      <Text size="xs" fw={700}>
        {item.kind === 'badge_slots' ? `+${item.value}` : item.kind === 'wear' ? '🧥' : item.kind === 'prefix' ? item.value : 'Аа'}
      </Text>
    </div>
  )
}

export function PersonalizationPage() {
  const queryClient = useQueryClient()
  const [error, setError] = useState<string | null>(null)
  const mobile = useIsMobile()
  const [groupValue, setGroupValue] = useState('jacket')
  const state = useQuery({ queryKey: ['looks'], queryFn: () => api<PersonalizationState>('/game/looks/') })
  const profile = useQuery({ queryKey: ['profile', 'me'], queryFn: () => api<Profile>('/game/profile/me/') })

  const onDone = (data: PersonalizationState) => {
    setError(null)
    queryClient.setQueryData(['looks'], data)
    queryClient.invalidateQueries({ queryKey: ['profile'] })
    queryClient.invalidateQueries({ queryKey: ['rating'] })
  }
  const onError = (err: unknown) => setError(err instanceof ApiError ? err.message : 'Ошибка')
  const act = useMutation({
    mutationFn: ({ path }: { path: string }) => api<PersonalizationState>(path, { method: 'POST' }),
    onSuccess: onDone,
    onError,
  })

  if (state.isPending || profile.isPending) return <PageSkeleton rows={3} height={140} />
  if (state.error || profile.error) return <Alert color="red">Не удалось загрузить персонализацию</Alert>
  const s = state.data
  // предпросмотр: профиль с текущим оформлением
  const preview: Profile = { ...profile.data, look: s.look, worn_badge_ids: s.worn_badge_ids }

  return (
    <>
      <Group justify="space-between" mb="md">
        <Title order={2}>Персонализация</Title>
        <Paper withBorder px="md" py={6}>
          <Text size="sm">
            Баллов на оформление: <b>{s.balance}</b>
          </Text>
        </Paper>
      </Group>
      <Text size="sm" c="dimmed" mb="md">
        Знаки отличия на куртке выдаются по Положению о символике РСО и не продаются. За баллы меняется только
        оформление. Покупка не уменьшает рейтинг: он считается по заработанным баллам.
      </Text>
      {error && (
        <Alert color="red" mb="md" withCloseButton onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <SimpleGrid cols={{ base: 1, md: 2 }} mb="lg">
        <Paper p="md" radius="md" withBorder style={profileCardStyle(s.look.background, s.look.frame)}>
          <Paper p="xs" radius="sm" bg="var(--mantine-color-body)" mb="xs" style={{ display: 'inline-block' }}>
            <Nick name={preview.user.full_name} nick={s.look} size="lg" fw={700} withTitle />
          </Paper>
          <Jacket profile={preview} side="front" />
        </Paper>
        <BadgeLayout profile={preview} slots={s.badge_slots} onSaved={onDone} onError={onError} />
      </SimpleGrid>

      {mobile && (
        <Tabs value={groupValue} onChange={(v) => v && setGroupValue(v)} mb="xs">
          <Tabs.List grow>
            {GROUPS.map((g) => (
              <Tabs.Tab key={g.value} value={g.value}>
                {g.label}
              </Tabs.Tab>
            ))}
          </Tabs.List>
        </Tabs>
      )}
      {(mobile ? SECTIONS.filter((x) => GROUPS.find((g) => g.value === groupValue)!.kinds.includes(x.kind)) : SECTIONS).map((section) => {
        const items = s.catalog.filter((c) => c.kind === section.kind)
        if (!items.length) return null
        const equipped = items.find((i) => i.equipped)
        return (
          <div key={section.kind}>
            <Group justify="space-between" mt="md" mb={4}>
              <Title order={4}>{section.title}</Title>
              {equipped && section.kind !== 'badge_slots' && (
                <Button size="compact-xs" variant="subtle" color="gray"
                  onClick={() => act.mutate({ path: `/game/looks/unequip/${section.kind}/` })}>
                  Снять
                </Button>
              )}
            </Group>
            {section.hint && (
              <Text size="xs" c="dimmed" mb={4}>
                {section.hint}
              </Text>
            )}
            <SimpleGrid cols={{ base: 1, xs: 2, md: 4 }}>
              {items.map((item) => {
                const isSlots = item.kind === 'badge_slots'
                let action: React.ReactNode
                if (item.equipped) action = <Badge color="green">надето</Badge>
                else if (item.owned && isSlots) action = <Badge color="green">есть</Badge>
                else if (item.owned) {
                  action = (
                    <Button size="compact-xs" variant="light" loading={act.isPending}
                      onClick={() => act.mutate({ path: `/game/looks/${item.id}/equip/` })}>
                      Надеть
                    </Button>
                  )
                } else if (item.admin_only) {
                  action = <Text size="xs" c="dimmed">выдаёт админ</Text>
                } else if (!item.available) {
                  action = <Text size="xs" c="dimmed">с {item.min_level_points} баллов</Text>
                } else {
                  action = (
                    <Button size="compact-xs" disabled={s.balance < item.price} loading={act.isPending}
                      onClick={() => window.confirm(`Потратить ${item.price} баллов на «${item.name}»?`) &&
                        act.mutate({ path: `/game/looks/${item.id}/buy/` })}>
                      {item.price} баллов
                    </Button>
                  )
                }
                return (
                  <Card key={item.id} withBorder padding="xs" style={{ opacity: item.available || item.owned ? 1 : 0.55 }}>
                    <Group wrap="nowrap" gap="xs">
                      <Swatch item={item} />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <Text size="sm" fw={500} truncate>
                          {item.name}
                        </Text>
                        <Group gap={4} mt={2}>
                          {item.admin_only && (
                            <Badge size="xs" color="grape" variant="light" title="Пасхалка: не продаётся, выдаёт администратор">
                              🥚 пасхалка
                            </Badge>
                          )}
                          {action}
                        </Group>
                      </div>
                    </Group>
                  </Card>
                )
              })}
            </SimpleGrid>
          </div>
        )
      })}
    </>
  )
}

/** Раскладка: какие значки мероприятий носить на куртке. */
function BadgeLayout({ profile, slots, onSaved, onError }: {
  profile: Profile
  slots: number
  onSaved: (s: PersonalizationState) => void
  onError: (e: unknown) => void
}) {
  const [chosen, setChosen] = useState<number[]>(profile.worn_badge_ids)
  const save = useMutation({
    mutationFn: () => api<PersonalizationState>('/game/looks/badges/', { method: 'POST', body: { event_ids: chosen } }),
    onSuccess: onSaved,
    onError,
  })
  const badges = [...profile.badges].reverse()

  return (
    <Paper withBorder p="md" id="badges">
      <Group justify="space-between" mb="xs">
        <Text fw={600}>
          Значки на куртке · {chosen.length} из {slots}
        </Text>
        <Button size="xs" loading={save.isPending} onClick={() => save.mutate()}>
          Сохранить раскладку
        </Button>
      </Group>
      <Text size="xs" c="dimmed" mb="sm">
        По Положению значки участника мероприятий носят на правом кармане и правой стороне воротника.
        Остальные остаются в коллекции профиля.
      </Text>
      {badges.length === 0 && <Text c="dimmed" size="sm">Значков пока нет.</Text>}
      <Stack gap={6} mah={420} style={{ overflowY: 'auto' }}>
        {badges.map((b) => {
          const checked = chosen.includes(b.event_id)
          return (
            <Group key={b.event_id} gap="xs" wrap="nowrap">
              <Checkbox
                aria-label={`Носить: ${b.title}`}
                checked={checked}
                disabled={!checked && chosen.length >= slots}
                onChange={(e) => {
                  const on = e.currentTarget.checked
                  setChosen((c) => (on ? [...c, b.event_id] : c.filter((x) => x !== b.event_id)))
                }}
              />
              <BadgeIcon title={b.title} sphere={b.sphere_name} date={b.starts_at} image={b.image} size={30} />
              <Text size="sm" truncate>
                {b.title}
              </Text>
            </Group>
          )
        })}
      </Stack>
    </Paper>
  )
}
