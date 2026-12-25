// Every call to the backend goes through this folder.

export class ApiError extends Error {
  constructor(message, status, code) {
    super(message)
    this.status = status
    this.code = code
  }
}

function describe(body, status) {
  if (body?.message) return body.message
  // Validation errors arrive as a list of {loc, msg}.
  if (Array.isArray(body?.detail)) {
    return body.detail.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join('. ')
  }
  return `Request failed (${status}).`
}

export async function request(path, { method = 'GET', body } = {}) {
  let response
  try {
    response = await fetch(path, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError('Cannot reach the server. Check your connection.', 0)
  }
  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(describe(data, response.status), response.status, data?.code)
  return data
}
