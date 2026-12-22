// Every call to the backend goes through this folder.

export async function getHealth() {
  const response = await fetch('/health')
  if (!response.ok) throw new Error(`Health check failed: ${response.status}`)
  return response.json()
}
