import { expect, test, type Page } from '@playwright/test'

const password = 'Passw0rd!'

async function register(page: Page, username: string, nickname: string) {
  await page.goto('/#/register')
  await page.getByLabel('昵称').fill(nickname)
  await page.getByLabel('用户名').fill(username)
  await page.getByLabel('密码', { exact: true }).fill(password)
  await page.getByLabel('确认密码').fill(password)
  await page.getByRole('button', { name: '注册并登录' }).click()
  await expect(page).toHaveURL(/#\/$/)
}

test('发布商品到完成交易、消息与评价的浏览器闭环', async ({ browser }) => {
  const suffix = `${Date.now()}${Math.floor(Math.random() * 1000)}`
  const sellerName = `e2e_sell_${suffix}`
  const buyerName = `e2e_buy_${suffix}`
  const title = `E2E 九成新自行车 ${suffix}`

  const sellerContext = await browser.newContext()
  const buyerContext = await browser.newContext()
  const seller = await sellerContext.newPage()
  const buyer = await buyerContext.newPage()

  try {
    await register(seller, sellerName, '浏览器测试卖家')
    await seller.goto('/#/products/new')
    await expect(seller.locator('#product-title')).toBeVisible()
    await expect(seller.locator('#product-category option')).not.toHaveCount(0)
    await seller.locator('#product-title').fill(title)
    await seller.locator('#product-description').fill('浏览器 E2E 用商品，九成新，东门面交。')
    await seller.locator('#product-price').fill('520')
    await seller.locator('#product-category').selectOption('4')
    await seller.locator('#product-condition').selectOption('LIKE_NEW')
    await seller.getByRole('button', { name: '发布闲置' }).click()
    await expect(seller).toHaveURL(/#\/products\/\d+$/)
    const productUrl = seller.url()

    await register(buyer, buyerName, '浏览器测试买家')
    await buyer.goto(productUrl)
    await buyer.getByRole('button', { name: '申请购买' }).click()
    await buyer.getByPlaceholder('例如：东门快递站').fill('东门快递站')
    await buyer.getByPlaceholder('可以说明想要的配件、交易方式等').fill('今晚六点可以吗？')
    await buyer.getByRole('button', { name: '提交购买申请' }).click()
    await expect(buyer.getByText('购买申请已提交', { exact: true })).toBeVisible()
    await buyer.getByRole('link', { name: '查看订单' }).click()
    await expect(buyer).toHaveURL(/#\/orders\/\d+$/)
    const orderUrl = buyer.url()

    await seller.goto(orderUrl)
    await expect(seller.getByRole('heading', { name: title })).toBeVisible()
    await seller.getByRole('button', { name: '接受订单' }).click()
    await seller.getByRole('dialog').getByRole('button', { name: '接受订单' }).click()
    await expect(seller.getByText('待交接', { exact: true }).first()).toBeVisible()

    await seller.locator('#order-message').fill('东门快递站见面，到了联系。')
    await seller.getByRole('button', { name: '发送' }).click()
    await expect(seller.getByText('东门快递站见面，到了联系。')).toBeVisible()

    await buyer.reload()
    await expect(buyer.getByText('东门快递站见面，到了联系。')).toBeVisible()

    await seller.getByRole('button', { name: '确认已交付' }).click()
    await seller.getByRole('dialog').getByRole('button', { name: '确认已交付' }).click()
    await expect(seller.getByText('待买家确认', { exact: true }).first()).toBeVisible()

    await buyer.reload()
    await buyer.getByRole('button', { name: '确认收货' }).click()
    await buyer.getByRole('dialog').getByRole('button', { name: '确认收货' }).click()
    await expect(buyer.getByText('已完成', { exact: true }).first()).toBeVisible()

    await buyer.locator('#review-content').fill('面交顺利，商品与描述一致。')
    await buyer.getByRole('button', { name: '提交评价' }).click()
    await expect(buyer.getByText('你已完成评价，感谢你的反馈。')).toBeVisible()
    await expect(buyer.getByText('面交顺利，商品与描述一致。')).toBeVisible()

    await buyer.goto('/#/notifications')
    await expect(buyer.getByText('卖家已接受订单')).toBeVisible()
    await expect(buyer.getByText('卖家已标记面交')).toBeVisible()

    await seller.goto('/#/notifications')
    await expect(seller.getByText('交易已完成')).toBeVisible()
  } finally {
    await sellerContext.close()
    await buyerContext.close()
  }
})
