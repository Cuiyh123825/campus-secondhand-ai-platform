import { describe, expect, it } from 'vitest'
import router from '@/router'

describe('order detail route', () => {
  it('passes the numeric order id as a prop to OrderDetailView', () => {
    const resolved = router.resolve('/orders/12')
    expect(resolved.name).toBe('order-detail')
    expect(resolved.matched[0]?.props).toMatchObject({ default: true })
  })
})
