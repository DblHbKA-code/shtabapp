import { AppShell, Burger, Button, Group, Menu, NavLink, Text, UnstyledButton } from '@mantine/core'
import { useDisclosure } from '@mantine/hooks'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from './auth'
import { NotificationBell } from './components/NotificationBell'

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [opened, { toggle, close }] = useDisclosure()

  const links = [
    { to: '/', label: 'Главная', exact: true },
    { to: '/profile', label: 'Моя бойцовка', exact: true },
    { to: '/events', label: 'Мероприятия', exact: false },
    { to: '/rating', label: 'Рейтинг', exact: true },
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

  return (
    <AppShell
      header={{ height: 56 }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: !opened } }}
      padding="md"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="xs" wrap="nowrap">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" aria-label="Меню" />
            <UnstyledButton component={Link} to="/">
              <Text fw={700} c="red.8">
                Штаб СО КубГАУ
              </Text>
            </UnstyledButton>
          </Group>
          <Group gap={4} wrap="nowrap">
          <NotificationBell />
          <Menu position="bottom-end">
            <Menu.Target>
              <Button variant="subtle" color="gray" style={{ maxWidth: 220 }}>
                <Text truncate size="sm">
                  {user?.full_name}
                </Text>
              </Button>
            </Menu.Target>
            <Menu.Dropdown>
              <Menu.Item onClick={() => navigate('/change-password')}>Сменить пароль</Menu.Item>
              {user?.is_staff && (
                <Menu.Item component="a" href="/admin/">
                  Админка
                </Menu.Item>
              )}
              <Menu.Item color="red" onClick={logout}>
                Выйти
              </Menu.Item>
            </Menu.Dropdown>
          </Menu>
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="xs">
        {links.map((l) => (
          <NavLink
            key={l.to}
            component={Link}
            to={l.to}
            label={l.label}
            active={l.exact ? location.pathname === l.to : location.pathname.startsWith(l.to)}
            onClick={close}
          />
        ))}
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  )
}
