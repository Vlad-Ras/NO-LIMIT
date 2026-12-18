import { useState } from 'react'
import { api } from '../api'

export default function Account({ signup }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const next = new URLSearchParams(location.search).get('next') || ''
  const target = /^\/(upload|watch\/\d+)\/$/.test(next) ? next : '/'
  async function submit(e) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    setBusy(true)
    try {
      await api(signup ? 'register/' : 'login/', data)
      location.assign(target)
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }
  return (
    <form className="panel" onSubmit={submit}>
      <h1>{signup ? 'Регистрация' : 'Вход'}</h1>
      <label>
        Имя пользователя
        <input
          name="username"
          required
          maxLength={150}
          autoComplete="username"
        />
      </label>
      <label>
        Пароль
        <input
          type="password"
          name={signup ? 'password1' : 'password'}
          required
          autoComplete={signup ? 'new-password' : 'current-password'}
        />
      </label>
      {signup && (
        <label>
          Повторите пароль
          <input
            type="password"
            name="password2"
            required
            autoComplete="new-password"
          />
        </label>
      )}
      {error && <p role="alert">{error}</p>}
      <button className="cta" disabled={busy}>
        {signup ? 'Создать аккаунт' : 'Войти'}
      </button>
      <a
        href={
          (signup ? '/login/' : '/register/') +
          '?next=' +
          encodeURIComponent(target)
        }
      >
        {signup ? 'Уже есть аккаунт? Войти' : 'Регистрация'}
      </a>
    </form>
  )
}
