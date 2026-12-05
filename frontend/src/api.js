let onUnauthorized = () => {}
let onNoPlayer = () => {}

export function setAuthHandlers({ unauthorized, noPlayer }) {
  onUnauthorized = unauthorized
  onNoPlayer = noPlayer
}

export async function api(method, path, body) {
  const res = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  })
  let data = null
  try {
    data = await res.json()
  } catch {
    data = null
  }
  if (res.status === 401 && path !== '/api/login') onUnauthorized()
  if (res.status === 409) onNoPlayer()
  if (!res.ok) {
    let message = `请求失败（${res.status}）`
    if (typeof data?.detail === 'string') message = data.detail
    else if (Array.isArray(data?.detail)) message = '输入内容有误，请检查'
    const err = new Error(message)
    err.status = res.status
    throw err
  }
  return data
}
