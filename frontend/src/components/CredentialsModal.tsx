import { Alert, Button, CopyButton, Paper, Stack, Table, Text } from '@mantine/core'
import { saveBlob } from '../api'
import type { Credentials } from '../types'
import { MobileModal } from './MobileModal'

/** CSV с BOM: Excel открывает кириллицу без «кракозябр». */
function downloadCsv(items: Credentials[]) {
  const escape = (s: string) => `"${s.replace(/"/g, '""')}"`
  const lines = [
    ['ФИО', 'Логин', 'Временный пароль'].join(';'),
    ...items.map((c) => [c.full_name, c.username, c.password].map(escape).join(';')),
  ]
  const blob = new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })
  saveBlob(blob, 'dostupy.csv')
}

function credentialsText(items: Credentials[]) {
  return items
    .map((c) => `${c.full_name}\nЛогин: ${c.username}\nПароль: ${c.password}`)
    .join('\n\n')
}

export function CredentialsModal({
  items,
  onClose,
  title = 'Данные для входа',
}: {
  items: Credentials[] | null
  onClose: () => void
  title?: string
}) {
  return (
    <MobileModal
      opened={Boolean(items?.length)}
      onClose={onClose}
      title={title}
      size="lg"
      footer={
        items && (
          <>
            <CopyButton value={credentialsText(items)}>
              {({ copied, copy }) => (
                <Button variant="light" onClick={copy}>
                  {copied ? 'Скопировано' : 'Скопировать'}
                </Button>
              )}
            </CopyButton>
            <Button variant="light" onClick={() => downloadCsv(items)}>
              Скачать для Excel
            </Button>
            <Button onClick={onClose}>Готово</Button>
          </>
        )
      }
    >
      {items && (
        <Stack>
          <Alert color="yellow">
            Пароли показываются только сейчас. Передайте их лично. При первом входе система
            попросит сменить пароль.
          </Alert>
          <Stack gap="xs" hiddenFrom="sm">
            {items.map((c) => (
              <Paper key={c.username} withBorder p="sm">
                <Text fw={600}>{c.full_name}</Text>
                <Text size="sm">
                  Логин: <Text span ff="monospace">{c.username}</Text>
                </Text>
                <Text size="sm">
                  Пароль: <Text span ff="monospace">{c.password}</Text>
                </Text>
              </Paper>
            ))}
          </Stack>
          <Table.ScrollContainer minWidth={420} visibleFrom="sm">
            <Table striped>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>ФИО</Table.Th>
                  <Table.Th>Логин</Table.Th>
                  <Table.Th>Пароль</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {items.map((c) => (
                  <Table.Tr key={c.username}>
                    <Table.Td>{c.full_name}</Table.Td>
                    <Table.Td>
                      <Text ff="monospace">{c.username}</Text>
                    </Table.Td>
                    <Table.Td>
                      <Text ff="monospace">{c.password}</Text>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
        </Stack>
      )}
    </MobileModal>
  )
}
