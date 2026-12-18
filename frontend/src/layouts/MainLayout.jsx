import { Search, Upload, LogOut } from 'lucide-react'
import { useState } from 'react'
import { api } from '../api'

export default function MainLayout({ user, children }) {
  const [error, setError] = useState('')
  async function logout() {
    try {
      await api('logout/', {})
      location.assign('/')
    } catch (e) {
      setError(e.message)
    }
  }
  return (
    <>
      <header>
        <div className="shell top">
          <a href="/" className="brand" aria-label="NO LIMIT, главная">
            NO<span>LIMIT</span>
          </a>
          <form role="search" action="/" className="search">
            <input
              type="search"
              name="q"
              maxLength={120}
              placeholder="Поиск видео"
              aria-label="Поиск видео"
              defaultValue={new URLSearchParams(location.search).get('q') || ''}
            />
            <button aria-label="Найти">
              <Search size={20} />
            </button>
          </form>
          <nav>
            {user.moderator && <a href="/moderation/">Модерация</a>}
            {user.username ? (
              <>
                <a className="cta" href="/upload/">
                  <Upload size={17} />
                  Загрузить
                </a>
                <button
                  onClick={logout}
                  title={'Выйти · ' + user.username}
                  aria-label="Выйти"
                >
                  <LogOut size={20} />
                </button>
              </>
            ) : (
              <>
                <a href="/login/">Войти</a>
                <a href="/register/" className="cta">
                  Регистрация
                </a>
              </>
            )}
          </nav>
        </div>
      </header>
      <main className="shell">
        {error && <p role="alert">{error}</p>}
        {children}
      </main>
      <footer className="shell">
        <strong>NO LIMIT</strong>
        <span>Экстремальный спорт</span>
      </footer>
    </>
  )
}
