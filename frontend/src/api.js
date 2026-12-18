let csrf
export async function api(path, body) {
  const response = await fetch(
    '/api/' + path,
    body
      ? {
          method: 'POST',
          body: body instanceof FormData ? body : new URLSearchParams(body),
          headers: { 'X-CSRFToken': csrf },
        }
      : {},
  )
  const data = response.headers
    .get('content-type')
    ?.includes('application/json')
    ? await response.json()
    : null
  if (!response.ok || !data) {
    if (response.status === 404) throw new Error('Ролик недоступен.')
    if (response.status === 403)
      throw new Error('Нет доступа. Обновите страницу и проверьте вход.')
    throw new Error(
      data?.error || 'Не удалось выполнить запрос. Попробуйте ещё раз.',
    )
  }
  if (data.csrf) csrf = data.csrf
  return data
}

export function date(value) {
  return new Date(value).toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}
