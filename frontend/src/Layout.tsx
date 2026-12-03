import {
  ActionIcon, AppShell, Avatar, Button, Drawer, Group, Menu, NavLink, SimpleGrid, Stack, Text, UnstyledButton,
} from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import type { ReactNode } from 'react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from './auth'
import { AssistantButton } from './components/assistant'
import { NotificationBell } from './components/NotificationBell'

type NavItem = { to: string; label: string; exact: boolean }

const svg = (children: ReactNode) => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
)

const ICONS: Record<string, ReactNode> = {
  '/': svg(<><path d="M3 11l9-8 9 8" /><path d="M5 10v10h14V10" /></>),
  '/events': svg(<><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></>),
  '/rating': svg(<><path d="M8 21h8M12 17v4" /><path d="M7 4h10v5a5 5 0 0 1-10 0z" /><path d="M7 6H4v1a3 3 0 0 0 3 3M17 6h3v1a3 3 0 0 1-3 3" /></>),
  '/profile': svg(<><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6" /></>),
  more: svg(<><circle cx="5" cy="12" r="1.5" /><circle cx="12" cy="12" r="1.5" /><circle cx="19" cy="12" r="1.5" /></>),
}

const initials = (name?: string) =>
  (name ?? '')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0])
    .join('')
    .toUpperCase()

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [moreOpened, { open: openMore, close: closeMore }] = useDisclosure()

  const isActive = (l: NavItem) => (l.exact ? location.pathname === l.to : location.pathname.startsWith(l.to))

  const main: NavItem[] = [
    { to: '/', label: 'Главная', exact: true },
    { to: '/events', label: 'Мероприятия', exact: false },
    { to: '/rating', label: 'Рейтинг', exact: true },
    { to: '/profile', label: 'Бойцовка', exact: true },
  ]
  const more: NavItem[] = [
    { to: '/looks', label: 'Персонализация', exact: true },
    ...(user?.membership
      ? [{ to: `/squads/${user.membership.squad_id}`, label: `Мой отряд: ${user.membership.squad_name}`, exact: true }]
      : []),
    { to: '/squads', label: 'Отряды', exact: true },
    { to: '/hq', label: 'Штаб', exact: false },
    ...(user?.permissions.is_hq_staff || user?.permissions.commanded_squad_ids.length
      ? [{ to: '/reports', label: 'Отчётность', exact: false }]
      : []),
  ]
  // боковая панель на десктопе: прежний порядок пунктов
  const sidebar: NavItem[] = [main[0], { ...main[3], label: 'Моя бойцовка' }, main[1], main[2], ...more]
  const moreActive = more.some(isActive)

  const userMenu = (
    <>
      <Menu.Label>{user?.full_name}</Menu.Label>
      <Menu.Item onClick={() => navigate('/change-password')}>Сменить пароль</Menu.Item>
      {user?.is_staff && (
        <Menu.Item component="a" href="/admin/">
          Админка
        </Menu.Item>
      )}
      <Menu.Item color="red" onClick={logout}>
        Выйти
      </Menu.Item>
    </>
  )

  return (
    <AppShell
      header={{ height: 'calc(56px + env(safe-area-inset-top))' }}
      footer={{ height: { base: 'calc(56px + env(safe-area-inset-bottom))', sm: 0 } }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: true } }}
      padding="md"
    >
      {/* в режиме «На экран Домой» страница идёт под строкой состояния: отступ сверху нужен */}
      <AppShell.Header style={{ boxSizing: 'border-box', paddingTop: 'env(safe-area-inset-top)' }}>
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <UnstyledButton component={Link} to="/" style={{ display: 'flex', alignItems: 'center', minHeight: 44 }}>
            <Text fw={700} c="red.8" style={{ whiteSpace: 'nowrap' }}>
              <Text span hiddenFrom="sm" inherit>
                Штаб СО
              </Text>
              <Text span visibleFrom="sm" inherit>
                Штаб СО КубГАУ
              </Text>
            </Text>
          </UnstyledButton>
          <Group gap={4} wrap="nowrap">
            <AssistantButton />
            <NotificationBell />
            <Menu position="bottom-end">
              <Menu.Target>
                <Button variant="subtle" color="gray" visibleFrom="sm" style={{ maxWidth: 220 }}>
                  <Text truncate size="sm">
                    {user?.full_name}
                  </Text>
                </Button>
              </Menu.Target>
              <Menu.Dropdown>{userMenu}</Menu.Dropdown>
            </Menu>
            <Menu position="bottom-end">
              <Menu.Target>
                <ActionIcon variant="subtle" color="gray" size={44} radius="xl" hiddenFrom="sm" aria-label="Профиль и выход">
                  <Avatar color="red" size={36} radius="xl">
                    {initials(user?.full_name)}
                  </Avatar>
                </ActionIcon>
              </Menu.Target>
              <Menu.Dropdown>{userMenu}</Menu.Dropdown>
            </Menu>
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="xs" visibleFrom="sm">
        {sidebar.map((l) => (
          <NavLink key={l.to} component={Link} to={l.to} label={l.label} active={isActive(l)} />
        ))}
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>

      <AppShell.Footer hiddenFrom="sm" p={0} component="nav" aria-label="Основная навигация"
        style={{ boxSizing: 'border-box', paddingBottom: 'env(safe-area-inset-bottom)' }}>
        <SimpleGrid cols={5} spacing={0} h={56}>
          {main.map((l) => (
            <UnstyledButton
              key={l.to}
              component={Link}
              to={l.to}
              aria-current={isActive(l) ? 'page' : undefined}
              style={tabStyle(isActive(l))}
            >
              <TabLabel icon={ICONS[l.to]} label={l.label} active={isActive(l)} />
            </UnstyledButton>
          ))}
          <UnstyledButton onClick={openMore} style={tabStyle(moreActive)}>
            <TabLabel icon={ICONS.more} label="Ещё" active={moreActive} />
          </UnstyledButton>
        </SimpleGrid>
      </AppShell.Footer>

      <Drawer
        opened={moreOpened}
        onClose={closeMore}
        position="bottom"
        title="Ещё"
        hiddenFrom="sm"
        styles={{ content: { paddingBottom: 'env(safe-area-inset-bottom)' } }}
      >
        <Stack gap={4}>
          {more.map((l) => (
            <NavLink
              key={l.to}
              component={Link}
              to={l.to}
              label={l.label}
              active={isActive(l)}
              onClick={closeMore}
              style={{ minHeight: 48 }}
            />
          ))}
        </Stack>
      </Drawer>
    </AppShell>
  )
}

const tabStyle = (active: boolean) => ({
  display: 'flex',
  flexDirection: 'column' as const,
  alignItems: 'center',
  justifyContent: 'center',
  gap: 2,
  minWidth: 0,
  minHeight: 44,
  color: active ? 'var(--mantine-color-red-text)' : 'var(--mantine-color-dimmed)',
})

function TabLabel({ icon, label, active }: { icon: ReactNode; label: string; active: boolean }) {
  return (
    <>
      {icon}
      <span style={{ fontSize: 'clamp(9px, 2.8vw, 11px)', letterSpacing: '-0.01em', lineHeight: 1.1, whiteSpace: 'nowrap', fontWeight: active ? 700 : 500 }}>{label}</span>
    </>
  )
}
