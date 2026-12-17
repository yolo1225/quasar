export async function readEventStream(url, { signal, headers, onEvent }) {
  const response = await fetch(url, { signal, headers })
  if (!response.ok || !response.body) {
    const error = new Error('实时连接暂不可用')
    error.status = response.status
    throw error
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    while (!signal.aborted) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      let boundary
      while ((boundary = buffer.indexOf('\n\n')) !== -1) {
        const chunk = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)
        const topic = chunk.match(/^event: (.+)$/m)?.[1]
        const id = chunk.match(/^id: (.+)$/m)?.[1]
        const data = chunk.match(/^data: (.+)$/m)?.[1]
        if (topic) await onEvent(topic, id, data ? JSON.parse(data) : {})
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
}
