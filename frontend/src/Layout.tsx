import { AppShell, Button, Container, Group, Menu, Text, UnstyledButton } from '@mantine/core'
import { Link, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from './auth'

export function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <AppShell header={{ height: 56 }} padding="md">
      <AppShell.Header>
        <Container size="lg" h="100%">
          <Group h="100%" justify="space-between" wrap="nowrap">
            <UnstyledButton component={Link} to="/">
              <Text fw={700} c="red.8">
                Штаб СО КубГАУ
              </Text>
            </UnstyledButton>
            <Menu position="bottom-end">
              <Menu.Target>
                <Button variant="subtle" color="gray">
                  {user?.full_name}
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
        </Container>
      </AppShell.Header>
      <AppShell.Main>
        <Container size="lg">
          <Outlet />
        </Container>
      </AppShell.Main>
    </AppShell>
  )
}
