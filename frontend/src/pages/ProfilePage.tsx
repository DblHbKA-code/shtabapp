import {
  ActionIcon, Alert, Anchor, Badge, Button, Card, Collapse, Group, List, Modal, NumberInput, Paper, Progress,
  SegmentedControl, Select, SimpleGrid, Stack, Text, Title, Tooltip,
} from '@mantine/core'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'
import { AdjustPointsModal } from '../components/AdjustPointsModal'
import { BadgeIcon } from '../components/BadgeIcon'
import { Jacket } from '../components/Jacket'
import { useIsMobile } from '../components/MobileModal'
import { PageSkeleton } from '../components/Skeletons'
import { Nick } from '../components/Nick'
import { formatDate } from '../format'
import { isDarkBackground, profileCardStyle } from '../lookStyles'
import type { Profile } from '../types'

const EX_KINDS = [
  { value: 'commander', label: 'Экс-командир' },
  { value: 'commissar', label: 'Экс-комиссар' },
  { value: 'methodist', label: 'Экс-мастер / методист' },
  { value: 'press', label: 'Экс-пресс-служба' },
  { value: 'direction_head', label: 'Экс-руководитель направления' },
]
const EX_LEVELS = [
  { value: 'squad', label: 'Отряд' },
  { value: 'hq', label: 'Штаб' },
]

/** Присвоение экс-нашивки руководством Штаба (п. 2.3.5 Положения). */
function ExPatchModal({ profile, opened, onClose }: { profile: Profile; opened: boolean; onClose: () => void }) {
  const queryClient = useQueryClient()
  const first = profile.ex_candidates?.[0]
  const [kind, setKind] = useState<string | null>(first?.kind ?? 'commander')
  const [level, setLevel] = useState<string | null>(first?.level ?? 'squad')
  const [from, setFrom] = useState<number | string>(() => first?.year_from ?? new Date().getFullYear() - 1)
  const [to, setTo] = useState<number | string>(() => first?.year_to ?? new Date().getFullYear())
  const [direction, setDirection] = useState<string | null>(first?.rso_direction || 'ssho')

  const award = useMutation({
    mutationFn: () =>
      api('/game/ex-patches/', {
        method: 'POST',
        body: {
          user: profile.user.id, kind, level, year_from: Number(from), year_to: Number(to),
          rso_direction: kind === 'direction_head' ? direction : '',
        },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['profile'] })
      onClose()
    },
  })

  return (
    <Modal opened={opened} onClose={onClose} title="Присвоить экс-нашивку">
      <Stack>
        <Text size="sm" c="dimmed">
          По Положению экс-нашивка присуждается решением собрания или штаба, одна каждого типа.
        </Text>
        {profile.ex_candidates && profile.ex_candidates.length > 0 && (
          <Alert color="blue" title="По истории должностей">
            <List size="sm">
              {profile.ex_candidates.map((c, i) => (
                <List.Item key={i}>
                  <Anchor component="button" size="sm" onClick={() => {
                    setKind(c.kind)
                    setLevel(c.level)
                    setFrom(c.year_from)
                    setTo(c.year_to)
                    if (c.rso_direction) setDirection(c.rso_direction)
                  }}>
                    {EX_KINDS.find((k) => k.value === c.kind)?.label} · {c.where} · {c.year_from}-{c.year_to}
                  </Anchor>
                </List.Item>
              ))}
            </List>
          </Alert>
        )}
        {award.error && <Alert color="red">{award.error instanceof ApiError ? award.error.message : 'Ошибка'}</Alert>}
        <Group grow>
          <Select label="Нашивка" data={EX_KINDS} value={kind} onChange={setKind} allowDeselect={false} />
          <Select label="Уровень" data={EX_LEVELS} value={level} onChange={setLevel} allowDeselect={false} />
        </Group>
        {kind === 'direction_head' && (
          <Select label="Направление" data={[{ value: 'ssho', label: 'ССхО' }, { value: 'seo', label: 'СЭО' }]}
            value={direction} onChange={setDirection} allowDeselect={false} />
        )}
        <Group grow>
          <NumberInput label="С года" value={from} onChange={setFrom} min={1950} max={2100} />
          <NumberInput label="По год" value={to} onChange={setTo} min={1950} max={2100} />
        </Group>
        <Group justify="flex-end">
          <Button variant="default" onClick={onClose}>
            Отмена
          </Button>
          <Button loading={award.isPending} onClick={() => award.mutate()}>
            Присвоить
          </Button>
        </Group>
      </Stack>
    </Modal>
  )
}

export function ProfilePage() {
  const { id } = useParams()
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const [adjusting, setAdjusting] = useState(false)
  const [awarding, setAwarding] = useState(false)
  const [side, setSide] = useState<'front' | 'back'>('front')
  const mobile = useIsMobile()
  // достижения: на телефоне по умолчанию свёрнуты, пока человек сам не выбрал
  const [achOpen, setAchOpen] = useState<boolean | null>(null)
  const key = id ?? 'me'
  const query = useQuery({
    queryKey: ['profile', key],
    queryFn: () => api<Profile>(`/game/profile/${key}/`),
  })
  const revoke = useMutation({
    mutationFn: (pid: number) => api(`/game/ex-patches/${pid}/`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['profile'] }),
  })

  if (query.isPending) return <PageSkeleton rows={4} height={120} />
  if (query.error) return <Alert color="red">Профиль не найден</Alert>
  const p = query.data
  const isSelf = p.user.id === user?.id
  const lv = p.level
  const progress =
    lv.next_min_points != null
      ? ((p.points.all_time - lv.min_points) / (lv.next_min_points - lv.min_points)) * 100
      : 100
  const achieved = p.achievements.filter((a) => a.achieved).length
  const dark = isDarkBackground(p.look.background)
  const ins = p.insignia
  const worn = new Set(p.worn_badge_ids)

  return (
    <>
      {/* шапка: фон, рамка и ник из персонализации */}
      <Paper p="lg" mb="md" radius="md" withBorder style={profileCardStyle(p.look.background, p.look.frame)}>
        <Group justify="space-between" align="flex-start">
          <div style={{ color: dark ? '#fff' : undefined }}>
            <Title order={2}>
              <Nick name={p.user.full_name} nick={p.look} size="inherit" fw={700} />
            </Title>
            {p.look.title && (
              <Text fs="italic" c={dark ? 'gray.3' : 'dimmed'}>
                {p.look.title}
              </Text>
            )}
            <Group gap={6} mt={6}>
              {p.squad && (
                <Badge variant="filled" color="red" component={Link} to={`/squads/${p.squad.id}`} style={{ cursor: 'pointer' }}>
                  {p.position?.display} · {p.squad.name}
                </Badge>
              )}
              {p.hq_positions.map((h) => (
                <Badge key={h.role + h.direction} variant="filled" color="grape">
                  {h.role_display}
                </Badge>
              ))}
              {p.user.study_group && <Badge variant="white" color="dark">{p.user.study_group}</Badge>}
              <Badge variant="white" color="dark">
                {lv.name}
              </Badge>
            </Group>
          </div>
          <Group gap="xs" className="action-grid">
            {isSelf && (
              <Button component={Link} to="/looks" variant="white" color="dark">
                Персонализация
              </Button>
            )}
            {p.can_adjust && (
              <Button variant="white" color="dark" onClick={() => setAdjusting(true)}>
                Баллы
              </Button>
            )}
            {p.can_adjust && (
              <Button variant="white" color="dark" onClick={() => setAwarding(true)}>
                Экс-нашивка
              </Button>
            )}
          </Group>
        </Group>
      </Paper>

      <Paper withBorder p="md" mb="md">
        <Group justify="space-between" mb="xs">
          <Text fw={600}>Бойцовка</Text>
          <SegmentedControl
            size="xs"
            value={side}
            onChange={(v) => setSide(v as 'front' | 'back')}
            data={[
              { value: 'front', label: 'Спереди' },
              { value: 'back', label: 'Накатка' },
            ]}
          />
        </Group>
        <div style={{ display: 'flex', justifyContent: 'center' }}>
          <Jacket profile={p} side={side} />
        </div>
        <Text size="xs" c="dimmed" ta="center" mt={4}>
          По Положению о символике и атрибутике РСО. Наведите на элемент, чтобы увидеть подпись.
        </Text>
      </Paper>

      <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md" mb="md">
        <Paper withBorder p="md">
          <Group justify="space-between">
            <div>
              <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
                Уровень
              </Text>
              <Text fz={22} fw={700}>
                {lv.name}
              </Text>
            </div>
            <div style={{ textAlign: 'right' }}>
              <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
                Всего баллов
              </Text>
              <Text fz={22} fw={700}>
                {p.points.all_time}
              </Text>
            </div>
          </Group>
          <Progress value={Math.max(0, Math.min(100, progress))} mt="xs" />
          <Text size="xs" c="dimmed" mt={4}>
            {lv.next_name ? `До уровня «${lv.next_name}»: ${lv.next_min_points! - p.points.all_time}` : 'Максимальный уровень'}
          </Text>
          <SimpleGrid cols={3} mt="sm">
            <div>
              <Text size="xs" c="dimmed">
                Сезон {p.season}
              </Text>
              <Text fw={700}>{p.points.season}</Text>
            </div>
            <div>
              <Text size="xs" c="dimmed">
                Место
              </Text>
              <Text fw={700}>{p.rank ? `${p.rank.place} из ${p.rank.of}` : '-'}</Text>
            </div>
            <div>
              <Text size="xs" c="dimmed">
                {p.points.balance != null ? 'На оформление' : 'Значков'}
              </Text>
              <Text fw={700}>{p.points.balance ?? p.badges.length}</Text>
            </div>
          </SimpleGrid>
        </Paper>

        <Paper withBorder p="md">
          <Text fw={600} mb={6}>
            Знаки отличия
          </Text>
          <Stack gap={4}>
            <Text size="sm">
              <b>Должность:</b> {ins.position_patches.map((x) => x.label).join(', ') || 'нашивки нет (кандидат)'}
            </Text>
            <Text size="sm">
              <b>Целинные кирпичи:</b> {ins.bricks.length ? ins.bricks.join(', ') : 'пока нет'}
            </Text>
            <Text size="sm">
              <b>Годички:</b>{' '}
              {ins.semester_patches.length
                ? ins.semester_patches.map((s) => `${s.squad_name} ${s.year}, ${s.location}`).join('; ')
                : 'пока нет'}
            </Text>
            <Group gap={4}>
              <Text size="sm">
                <b>Экс-нашивки:</b> {ins.ex_patches.length === 0 && 'нет'}
              </Text>
              {ins.ex_patches.map((e) => (
                <Badge key={e.id} variant="light" color="yellow" rightSection={p.can_adjust ? (
                  <ActionIcon size="xs" variant="transparent" color="red" aria-label="Снять экс-нашивку"
                    onClick={() => window.confirm(`Снять «${e.kind_display}»?`) && revoke.mutate(e.id)}>
                    ✕
                  </ActionIcon>
                ) : undefined}>
                  {e.kind_display} ({e.level_display}) {e.year_from}-{e.year_to}
                </Badge>
              ))}
            </Group>
            <Text size="sm">
              <b>Наградные знаки:</b> {achieved} из {p.achievements.length}
            </Text>
          </Stack>
        </Paper>
      </SimpleGrid>

      <Group justify="space-between" mt="lg" mb="xs" wrap="nowrap">
        <Title order={4}>
          Достижения · {achieved} из {p.achievements.length}
        </Title>
        <Button
          variant="subtle"
          color="gray"
          aria-expanded={achOpen ?? !mobile}
          onClick={() => setAchOpen(!(achOpen ?? !mobile))}
        >
          {achOpen ?? !mobile ? 'Свернуть' : 'Показать'}
        </Button>
      </Group>
      <Collapse expanded={achOpen ?? !mobile}>
      <SimpleGrid cols={{ base: 2, sm: 3, md: 5 }}>
        {p.achievements.map((a) => (
          <Card key={a.id} withBorder padding="sm" style={{ opacity: a.achieved ? 1 : 0.55 }}>
            <Text fz={26} lh={1}>
              {a.achieved ? a.icon : '🔒'}
            </Text>
            <Text fw={600} size="sm" mt={6}>
              {a.title}
            </Text>
            <Text size="xs" c="dimmed">
              {a.description}
            </Text>
            {!a.achieved && <Progress value={(a.progress / a.threshold) * 100} size="xs" mt={6} />}
            <Text size="xs" c="dimmed" mt={4}>
              {a.achieved ? `+${a.bonus_points} баллов` : `${a.progress} / ${a.threshold}`}
            </Text>
          </Card>
        ))}
      </SimpleGrid>
      </Collapse>

      <Group justify="space-between" mt="xl" mb="xs">
        <Title order={4}>Значки мероприятий · {p.badges.length}</Title>
        {isSelf && p.badges.length > 0 && (
          <Anchor component={Link} to="/looks#badges" size="sm" className="tap-link">
            Выбрать, какие носить
          </Anchor>
        )}
      </Group>
      {p.badges.length === 0 ? (
        <Text c="dimmed">Значки появляются после отметки присутствия на мероприятии.</Text>
      ) : (
        <Group gap="md">
          {[...p.badges].reverse().map((b) => (
            <Tooltip key={b.event_id}
              label={`${b.title} · ${formatDate(b.starts_at)} · ${b.role_display}${worn.has(b.event_id) ? ' · на куртке' : ''}`}
              withArrow>
              <Link to={`/events/${b.event_id}`} aria-label={b.title}
                style={{ opacity: worn.has(b.event_id) ? 1 : 0.6 }}>
                <BadgeIcon title={b.title} sphere={b.sphere_name} date={b.starts_at} image={b.image} size={58} />
              </Link>
            </Tooltip>
          ))}
        </Group>
      )}

      {p.adjustments && p.adjustments.length > 0 && (
        <>
          <Title order={4} mt="xl" mb="xs">
            Начисления Штаба
          </Title>
          <Stack gap={4}>
            {p.adjustments.map((a, i) => (
              <Text key={i} size="sm">
                <Text span fw={700} c={a.amount > 0 ? 'green' : 'red'}>
                  {a.amount > 0 ? '+' : ''}
                  {a.amount}
                </Text>{' '}
                {a.comment} · <Text span c="dimmed">{formatDate(a.created_at)}</Text>
              </Text>
            ))}
          </Stack>
        </>
      )}

      {p.can_adjust && (
        <>
          <AdjustPointsModal
            target={{ user: p.user.id, name: p.user.full_name }}
            opened={adjusting}
            onClose={() => setAdjusting(false)}
            onDone={() => queryClient.invalidateQueries({ queryKey: ['profile'] })}
          />
          {awarding && <ExPatchModal profile={p} opened={awarding} onClose={() => setAwarding(false)} />}
        </>
      )}
    </>
  )
}
