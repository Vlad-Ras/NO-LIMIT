import { useEffect, useState } from 'react'
import { api } from './api'
import MainLayout from './layouts/MainLayout'
import Home from './pages/Home'
import Account from './pages/Account'
import Watch from './pages/Watch'
import Upload from './pages/Upload'
import Moderation from './pages/Moderation'

const path = location.pathname
const watch = path.match(/^\/watch\/(\d+)\/$/)
const pages = {
  '/': Home,
  '/login/': Account,
  '/register/': Account,
  '/moderation/': Moderation,
  '/upload/': Upload,
}
const Page = watch ? Watch : pages[path]
export default function App() {
  const [user, setUser] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    api('session/')
      .then(setUser)
      .catch(() => setError('Нет связи с сервером. Обновите страницу.'))
  }, [])
  if (!user) return <p role="status">{error || 'Загрузка…'}</p>
  return (
    <MainLayout user={user}>
      {Page ? (
        <Page user={user} id={watch?.[1]} signup={path === '/register/'} />
      ) : (
        <h1>Страница не найдена</h1>
      )}
    </MainLayout>
  )
}
