import { describe, expect, it, vi } from 'vitest'
import { SseParser, readSse } from '@/services/sse'
import type { SseEvent } from '@/types/api'

function readerFor(chunks: string[]) {
  const encoder = new TextEncoder()
  let index = 0
  return {
    read: vi.fn(async () => {
      if (index >= chunks.length) {
        return { done: true, value: undefined }
      }
      const value = encoder.encode(chunks[index])
      index += 1
      return { done: false, value }
    }),
    releaseLock: vi.fn(),
  }
}

function responseWith(reader: ReturnType<typeof readerFor>): Response {
  return { body: { getReader: () => reader } } as unknown as Response
}

describe('SseParser', () => {
  it('parses named events and joins multi-line data', () => {
    const parser = new SseParser()
    const events = parser.feed(
      ': keep-alive\r\n' +
        'event: delta\r\n' +
        'data: {"text":"你"\r\n' +
        'data: }\r\n' +
        '\r\n',
    )

    expect(events).toEqual([{ event: 'delta', data: '{"text":"你"\n}' }])
  })

  it('uses the message event name by default and ignores a data-less block', () => {
    const parser = new SseParser()

    expect(parser.feed('event: ping\n\n')).toEqual([])
    expect(parser.feed('data: hello\n\n')).toEqual([{ event: 'message', data: 'hello' }])
  })

  it('keeps a partial frame until the next chunk or flush', () => {
    const parser = new SseParser()

    expect(parser.feed('event: meta\ndata: {"conversationId":')).toEqual([])
    expect(parser.feed('"c1"}\n\n')).toEqual([
      { event: 'meta', data: '{"conversationId":"c1"}' },
    ])

    expect(parser.feed('event: done\ndata: {"finishReason":"stop"}')).toEqual([])
    expect(parser.flush()).toEqual([
      { event: 'done', data: '{"finishReason":"stop"}' },
    ])
  })
})

describe('readSse', () => {
  it('decodes chunks split inside a frame and releases the reader', async () => {
    const reader = readerFor([
      'event: meta\ndata: {"conversationId":"c1","products":[]}\n\n',
      'event: delta\ndata: {"text":"你',
      '好"}\n\n',
      'event: done\ndata: {"finishReason":"stop"}\n\n',
    ])
    const received: SseEvent[] = []

    await readSse(responseWith(reader), (event) => received.push(event))

    expect(received.map((event) => event.event)).toEqual(['meta', 'delta', 'done'])
    expect(JSON.parse(received[1].data)).toEqual({ text: '你好' })
    expect(reader.releaseLock).toHaveBeenCalledOnce()
  })

  it('flushes a final frame that has no trailing blank line', async () => {
    const reader = readerFor(['event: done\ndata: {"finishReason":"stop"}'])
    const received: SseEvent[] = []

    await readSse(responseWith(reader), (event) => received.push(event))

    expect(received).toEqual([{ event: 'done', data: '{"finishReason":"stop"}' }])
  })

  it('stops before reading when the signal is already aborted', async () => {
    const reader = readerFor(['data: never\n\n'])
    const controller = new AbortController()
    controller.abort()

    await expect(
      readSse(responseWith(reader), () => undefined, controller.signal),
    ).rejects.toMatchObject({ name: 'AbortError' })
    expect(reader.read).not.toHaveBeenCalled()
    expect(reader.releaseLock).toHaveBeenCalledOnce()
  })

  it('rejects a response without a readable body', async () => {
    await expect(readSse({ body: null } as unknown as Response, () => undefined)).rejects.toThrow(
      'SSE 响应没有可读流',
    )
  })
})
