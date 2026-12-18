import VideoList from '../components/VideoList'

export default function Moderation({ user }) {
  if (!user.moderator) return <h1>Нет доступа</h1>
  return (
    <>
      <h1>Модерация</h1>
      <p>
        Скрытые видео доступны только модераторам.{' '}
        <a href="/admin/siteapp/video/">Открыть админку Django</a>
      </p>
      <VideoList moderate />
    </>
  )
}
