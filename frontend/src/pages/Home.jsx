import VideoList from '../components/VideoList'
import { ArrowUpRight } from 'lucide-react'
export default function Home({ user }) {
  const query = new URLSearchParams(location.search).get('q')?.trim() || ''
  return (
    <>
      {!query && (
        <section className="hero">
          <div className="intro">
            <strong>Экстремальный спорт</strong>
            <h1>
              Заезды
              <br />и <em>трюки</em>
            </h1>
            <a
              className="cta"
              href={user.username ? '/upload/' : '/login/?next=/upload/'}
            >
              Загрузить видео <ArrowUpRight size={19} />
            </a>
          </div>
        </section>
      )}
      {query ? (
        <h1>Результаты поиска по запросу «{query}»</h1>
      ) : (
        <h2 className="section-title">Новые видео</h2>
      )}
      <VideoList query={query} />
    </>
  )
}
