import { Alert, Button, CopyButton, Group, Modal, Stack, Table, Text } from '@mantine/core'
import { saveBlob } from '../api'
import type { Credentials } from '../types'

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
    <Modal opened={Boolean(items?.length)} onClose={onClose} title={title} size="lg">
      {items && (
        <Stack>
          <Alert color="yellow">
            Пароли показываются только сейчас. Передайте их лично. При первом входе система
            попросит сменить пароль.
          </Alert>
          <Table.ScrollContainer minWidth={420}>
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
          <Group justify="flex-end">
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
          </Group>
        </Stack>
      )}
    </Modal>
  )
}
