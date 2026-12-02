import { Center, Loader } from '@mantine/core'
import type { ReactNode } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './auth'
import { Layout } from './Layout'
import { AssistantPage } from './pages/AssistantPage'
import { ChangePasswordPage } from './pages/ChangePasswordPage'
import { EventFormPage } from './pages/EventFormPage'
import { EventPage } from './pages/EventPage'
import { EventsPage } from './pages/EventsPage'
import { HomePage } from './pages/HomePage'
import { HQPage } from './pages/HQPage'
import { LoginPage } from './pages/LoginPage'
import { ProfilePage } from './pages/ProfilePage'
import { RatingPage } from './pages/RatingPage'
import { ReportsPage } from './pages/ReportsPage'
import { PersonalizationPage } from './pages/PersonalizationPage'
import { SquadPage } from './pages/SquadPage'
import { SquadsPage } from './pages/SquadsPage'

/** Пускает только вошедших; с временным паролем отправляет на смену пароля. */
function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <Center mih="100dvh">
        <Loader />
      </Center>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (user.must_change_password && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />
  }
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/change-password"
        element={
          <RequireAuth>
            <ChangePasswordPage />
          </RequireAuth>
        }
      />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<HomePage />} />
        <Route path="squads" element={<SquadsPage />} />
        <Route path="squads/:id" element={<SquadPage />} />
        <Route path="hq" element={<HQPage />} />
        <Route path="events" element={<EventsPage />} />
        <Route path="events/new" element={<EventFormPage />} />
        <Route path="events/:id" element={<EventPage />} />
        <Route path="events/:id/edit" element={<EventFormPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="fighters/:id" element={<ProfilePage />} />
        <Route path="rating" element={<RatingPage />} />
        <Route path="looks" element={<PersonalizationPage />} />
        <Route path="assistant" element={<AssistantPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
