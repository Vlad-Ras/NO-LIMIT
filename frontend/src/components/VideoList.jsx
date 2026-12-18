import { useEffect, useState } from 'react'
import { api, date } from '../api'
import { Play } from 'lucide-react'

export default function VideoList({ query = '', moderate = false }) {
  const Heading = moderate || query ? 'h2' : 'h3'
  const [videos, setVideos] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(null)
  useEffect(() => {
    api('videos/?q=' + encodeURIComponent(query))
      .then((data) => setVideos(data.videos))
      .catch((e) => setError(e.message))
  }, [query])
  async function change(video) {
    setBusy(video.id)
    setError('')
    try {
      const { hidden } = await api('videos/' + video.id + '/visibility/', {
        hidden: video.hidden ? '0' : '1',
      })
      setVideos((rows) =>
        rows.map((row) => (row.id === video.id ? { ...row, hidden } : row)),
      )
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(null)
    }
  }
  if (!videos) return <p role="status">{error || 'Загружаем видео…'}</p>
  if (!videos.length)
    return (
      <p className="empty">
        {query ? (
          <>
            Ничего не найдено. <a href="/">Сбросить поиск</a>
          </>
        ) : moderate ? (
          'Нет роликов для проверки.'
        ) : (
          'Пока нет опубликованных видео.'
        )}
      </p>
    )
  return (
    <>
      {error && <p role="alert">{error}</p>}
      <div className="grid">
        {videos.map((video) => (
          <article key={video.id}>
            <a className="tile" href={'/watch/' + video.id + '/'}>
              <div className="cover">
                <img loading="lazy" src={'/cover/' + video.id + '/'} alt="" />
                <Play size={24} fill="currentColor" />
              </div>
              <Heading>
                {video.hidden && <span>Скрыто · </span>}
                {video.title}
              </Heading>
              <small>
                {video.author} · {date(video.created)}
              </small>
            </a>
            {moderate && (
              <button
                className="action"
                disabled={busy !== null}
                onClick={() => change(video)}
              >
                {video.hidden ? 'Вернуть в ленту' : 'Скрыть видео'}
              </button>
            )}
          </article>
        ))}
      </div>
    </>
  )
}
