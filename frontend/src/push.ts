// Подписка этого устройства на Web Push.
import { api } from './api'

export type PushState = 'unsupported' | 'disabled' | 'denied' | 'off' | 'on'

function keyToBytes(base64: string) {
  const padded = (base64 + '='.repeat((4 - (base64.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(padded)
  return Uint8Array.from(raw, (c) => c.charCodeAt(0))
}

export function pushSupported() {
  return 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
}

/** Текущее состояние: поддерживается ли, включено ли на сервере, подписано ли устройство. */
export async function pushState(): Promise<PushState> {
  if (!pushSupported()) return 'unsupported'
  const key = await api<{ enabled: boolean }>('/notifications/push/key/')
  if (!key.enabled) return 'disabled'
  if (Notification.permission === 'denied') return 'denied'
  const reg = await navigator.serviceWorker.ready
  return (await reg.pushManager.getSubscription()) ? 'on' : 'off'
}

export async function enablePush(): Promise<PushState> {
  const key = await api<{ enabled: boolean; public_key: string | null }>('/notifications/push/key/')
  if (!key.enabled || !key.public_key) return 'disabled'
  const permission = await Notification.requestPermission()
  if (permission !== 'granted') return permission === 'denied' ? 'denied' : 'off'
  const reg = await navigator.serviceWorker.ready
  const sub =
    (await reg.pushManager.getSubscription()) ??
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyToBytes(key.public_key) }))
  await api('/notifications/push/subscription/', { method: 'POST', body: sub.toJSON() })
  return 'on'
}

export async function disablePush(): Promise<PushState> {
  const reg = await navigator.serviceWorker.ready
  const sub = await reg.pushManager.getSubscription()
  if (sub) {
    await api('/notifications/push/subscription/', { method: 'DELETE', body: { endpoint: sub.endpoint } })
    await sub.unsubscribe()
  }
  return 'off'
}
