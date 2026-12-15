import type { SseEvent } from '@/types/api'

export class SseParser {
  private buffer = ''

  feed(chunk: string): SseEvent[] {
    this.buffer += chunk
    const events: SseEvent[] = []
    while (true) {
      const match = /\r?\n\r?\n/.exec(this.buffer)
      if (!match) {
        break
      }
      const block = this.buffer.slice(0, match.index)
      this.buffer = this.buffer.slice(match.index + match[0].length)
      const event = this.parseBlock(block)
      if (event) {
        events.push(event)
      }
    }
    return events
  }

  flush(): SseEvent[] {
    const block = this.buffer
    this.buffer = ''
    const event = this.parseBlock(block)
    return event ? [event] : []
  }

  private parseBlock(block: string): SseEvent | null {
    if (!block.trim()) {
      return null
    }
    let eventName = 'message'
    const dataLines: string[] = []
    for (const line of block.split(/\r?\n/)) {
      if (line.startsWith(':')) {
        continue
      }
      const colon = line.indexOf(':')
      const field = colon === -1 ? line : line.slice(0, colon)
      let value = colon === -1 ? '' : line.slice(colon + 1)
      if (value.startsWith(' ')) {
        value = value.slice(1)
      }
      if (field === 'event') {
        eventName = value
      } else if (field === 'data') {
        dataLines.push(value)
      }
    }
    if (dataLines.length === 0) {
      return null
    }
    return { event: eventName, data: dataLines.join('\n') }
  }
}

export async function readSse(
  response: Response,
  onEvent: (event: SseEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  if (!response.body) {
    throw new Error('SSE 响应没有可读流')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  const parser = new SseParser()
  const emit = (events: SseEvent[]) => {
    for (const event of events) {
      onEvent(event)
    }
  }

  try {
    while (true) {
      if (signal?.aborted) {
        throw new DOMException('Aborted', 'AbortError')
      }
      const { done, value } = await reader.read()
      if (done) {
        break
      }
      if (value) {
        emit(parser.feed(decoder.decode(value, { stream: true })))
      }
    }
    emit(parser.feed(decoder.decode()))
    emit(parser.flush())
  } finally {
    reader.releaseLock()
  }
}
