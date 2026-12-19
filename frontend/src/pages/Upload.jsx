import { useState } from 'react'
import { api } from '../api'
import { UploadCloud } from 'lucide-react'

export default function Upload({ user }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  if (!user.username)
    return <a href="/login/?next=/upload/">Войдите для загрузки</a>
  async function submit(e) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    if (!data.get('title').trim()) {
      setError('Введите название ролика.')
      return
    }
    if (!data.get('video').size) {
      setError('Выбран пустой файл. Выберите другое видео.')
      return
    }
    if (data.get('video').size > 250 * 1024 ** 2) {
      setError('Файл превышает 250 МБ.')
      return
    }
    setError('')
    setBusy(true)
    try {
      const video = await api('upload/', data)
      location.assign('/watch/' + video.id + '/')
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }
  return (
    <form className="panel" onSubmit={submit} onChange={() => setError('')}>
      <h1>Загрузка</h1>
      <label>
        Название
        <input
          name="title"
          placeholder="Например, первый спуск в Хибинах"
          required
          maxLength={120}
          disabled={busy}
        />
      </label>
      <label>
        Видео в формате MP4 или WebM, до 250 МБ
        <input
          type="file"
          name="video"
          accept="video/mp4,video/webm"
          required
          disabled={busy}
        />
      </label>
      {error && <p role="alert">{error}</p>}
      <button className="cta" disabled={busy}>
        <UploadCloud size={20} />
        {busy ? 'Загружаем видео…' : 'Опубликовать'}
      </button>
    </form>
  )
}
