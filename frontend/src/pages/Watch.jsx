import { useEffect, useState } from 'react'
import { ThumbsUp, ThumbsDown } from 'lucide-react'
import { api, date } from '../api'

export default function Watch({ user, id }) {
  const [video, setVideo] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const endpoint = 'videos/' + id + '/'
  useEffect(() => {
    api(endpoint)
      .then((data) => {
        document.title = data.title + ' — NO LIMIT'
        setVideo(data)
      })
      .catch((e) => setError(e.message))
  }, [endpoint])
  async function vote(value) {
    setBusy(true)
    setError('')
    try {
      const counts = await api(endpoint + 'vote/', { value })
      setVideo((current) => ({ ...current, ...counts }))
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }
  async function comment(e) {
    e.preventDefault()
    const form = e.currentTarget
    setBusy(true)
    setError('')
    try {
      const row = await api(endpoint + 'comment/', new FormData(form))
      setVideo((current) => ({
        ...current,
        comments: [row, ...current.comments],
      }))
      form.reset()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }
  if (!video) return <p role="status">{error || 'Загружаем ролик…'}</p>
  return (
    <article className="watch">
      <video
        controls
        playsInline
        preload="metadata"
        poster={'/cover/' + id + '/'}
        src={'/clip/' + id + '/'}
        aria-label={video.title}
      />
      <h1>
        {video.hidden && 'Скрыто · '}
        {video.title}
      </h1>
      <div className="meta">
        <span>
          {video.author} · {date(video.created)}
        </span>
        {user.username ? (
          <div className="votes">
            <button
              aria-pressed={video.mine === 1}
              disabled={busy}
              onClick={() => vote(1)}
            >
              <ThumbsUp size={18} /> Нравится {video.likes}
            </button>
            <button
              aria-pressed={video.mine === -1}
              disabled={busy}
              onClick={() => vote(-1)}
            >
              <ThumbsDown size={18} /> Не нравится {video.dislikes}
            </button>
          </div>
        ) : (
          <span>
            Нравится {video.likes} · Не нравится {video.dislikes}
          </span>
        )}
      </div>
      <h2>Комментарии · {video.comments.length}</h2>
      {user.username ? (
        <form onSubmit={comment}>
          <input
            name="text"
            aria-label="Комментарий"
            placeholder="Написать комментарий"
            maxLength={1000}
            required
            readOnly={busy}
          />
          <button className="cta" disabled={busy}>
            Отправить
          </button>
        </form>
      ) : (
        <a href={'/login/?next=/watch/' + id + '/'}>
          Войдите, чтобы оценить видео и оставить комментарий
        </a>
      )}
      {error && <p role="alert">{error}</p>}
      {video.comments.map((row) => (
        <div className="comment" key={row.id}>
          <b>{row.author}</b> <small>{date(row.created)}</small>
          <p>{row.text}</p>
        </div>
      ))}
    </article>
  )
}
