const assert = require('node:assert/strict')
const { randomUUID } = require('node:crypto')
const fs = require('node:fs')
const path = require('node:path')
const { chromium } = require(process.env.PHASE3_PLAYWRIGHT_MODULE || 'playwright')

const repo = path.resolve(__dirname, '../..')
const output = path.join(repo, 'output', 'playwright')
const origin = 'http://127.0.0.1:9000'
const baseline = process.env.PHASE3_BASELINE_URL
const discover = `${origin}/#/big-task03`
const fixtureTitle = '图书馆一楼遗失的蓝色校园卡'
const png = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXO0AAAAASUVORK5CYII=',
  'base64',
)

const button = (container, name) => container.getByRole('button', { name, exact: true })
const heading = (container, name) => container.getByRole('heading', { name, exact: true })
const dialogs = (page) => page.getByRole('dialog')

async function screenshot(page, name) {
  await page.screenshot({ path: path.join(output, `${name}.png`), animations: 'disabled' })
}

async function noOverflow(page) {
  const result = await page.evaluate(() => ({
    rendered: document.documentElement.scrollWidth,
    available: document.documentElement.clientWidth,
  }))
  assert.ok(result.rendered <= result.available + 1, JSON.stringify(result))
}

async function login(page, role) {
  await heading(page, '登录拾光').waitFor()
  await page.getByLabel('邮箱', { exact: true }).fill(`campus-${role}@example.com`)
  await page.getByLabel('密码', { exact: true }).fill('test-only-UI-phase3')
  await button(page, '登录').last().click()
  await button(page, '账号菜单').waitFor()
}

async function logout(page) {
  await button(page, '账号菜单').click()
  await page.getByText('退出登录', { exact: true }).click()
  await button(page, '登录').waitFor()
}

async function discoverItem(page, title) {
  await page
    .locator('.sg-clue')
    .filter({ has: heading(page, title) })
    .getByRole('button', { name: '查看详情' })
    .click()
  const dialog = dialogs(page).filter({ has: heading(page, title) })
  await dialog.waitFor()
  return dialog
}

async function visitorFlow(page) {
  const query = page.getByLabel('搜索物品、地点或描述')
  await query.fill('校园卡')
  await heading(page, fixtureTitle).waitFor()
  await button(page, '发布线索').click()
  await login(page, 'visitor')
  const editor = dialogs(page).filter({ has: heading(page, '发布线索') })
  await editor.waitFor()
  assert.equal(await query.inputValue(), '校园卡')
  async function fillItem() {
    await editor.getByLabel('物品名称（必填）').fill('浏览器验收校园卡和卡套')
    await editor
      .getByLabel('物品描述（必填）')
      .fill('阶段三验收使用的临时线索。蓝色卡套，图书馆一楼。')
  }
  await fillItem()
  await page.route('**/items/', (route) => route.abort('failed'))
  await button(editor, '发布线索').click()
  await editor.getByText(/线索保存结果待确认/).waitFor()
  assert.ok(await button(editor, '发布线索').isDisabled())
  await page.unroute('**/items/')
  await button(editor, '取消').click()
  await button(dialogs(page), '放弃编辑').click()
  await editor.waitFor({ state: 'hidden' })
  await button(page, '发布线索').click()
  await editor.waitFor()
  await fillItem()
  await editor.getByLabel('地点', { exact: true }).fill('图书馆服务台')
  await editor
    .locator('input[type=file]')
    .nth(1)
    .setInputFiles([
      { name: 'first.png', mimeType: 'image/png', buffer: png },
      { name: 'second.png', mimeType: 'image/png', buffer: png },
    ])
  await noOverflow(page)
  await screenshot(page, 'phase3-mobile-editor')
  await button(editor, '发布线索').click()
  await heading(page, '浏览器验收校园卡和卡套').waitFor()
  const published = await discoverItem(page, '浏览器验收校园卡和卡套')
  const photos = published.getByRole('button', { name: /查看图片/ })
  await photos.nth(1).waitFor()
  assert.equal(await photos.count(), 2)
  await screenshot(page, 'phase3-mobile-gallery')
  await button(published, '关闭详情').click()

  const detail = await discoverItem(page, fixtureTitle)
  const message =
    '阶段三浏览器验收：这是一条有意加长的留言，用于验证窄屏换行和通知跳转能正确定位。'.repeat(3)
  await detail.getByLabel('写留言').fill(message)
  await button(detail, '发送留言').click()
  await detail.getByText(message, { exact: true }).waitFor()
  await button(detail, '线索操作').click()
  await page.getByText('举报线索', { exact: true }).click()
  const report = dialogs(page).filter({ has: heading(page, '举报线索') })
  await report.getByLabel('举报原因').click()
  await page.getByText('其他', { exact: true }).last().click()
  await report.getByLabel('补充说明（选填）').fill('临时数据，用于走查审核。')
  await noOverflow(page)
  await screenshot(page, 'phase3-mobile-report')
  await button(report, '提交举报').click()
  await page.getByText(/举报已受理/).waitFor()
  await button(detail, '关闭详情').click()

  await button(page, '智能找物').click()
  const match = dialogs(page).filter({ has: heading(page, '智能找物') })
  await match.getByLabel('描述物品特征、时间和地点').fill('图书馆蓝色校园卡，带星星贴纸')
  await button(match, '开始匹配').click()
  await match.getByText(/基础规则匹配/).waitFor()
  await button(match, '查看线索详情').first().click()
  await button(dialogs(page), '关闭详情').click()
  await button(match, '可能匹配').first().click()
  await button(match, '撤回反馈').first().waitFor()
  await button(match, '撤回反馈').first().click()
  await button(match, '撤回反馈').first().waitFor({ state: 'hidden' })
  await screenshot(page, 'phase3-mobile-matching')
  await button(match, '关闭').click()
  await logout(page)
}

async function ownerFlow(page) {
  await button(page, '登录').click()
  await login(page, 'owner')
  await page.getByRole('button', { name: /^通知，/ }).click()
  const notices = dialogs(page).filter({ has: heading(page, '通知') })
  await notices.getByText('你的线索收到新留言', { exact: true }).first().waitFor()
  await noOverflow(page)
  await screenshot(page, 'phase3-mobile-notifications')
  const commentNotice = notices.locator('article').filter({ hasText: '你的线索收到新留言' }).first()
  await button(commentNotice, '查看线索').click()
  await heading(dialogs(page), fixtureTitle).waitFor()
  await button(dialogs(page), '关闭详情').click()
  await logout(page)
}

async function administratorFlow(page) {
  await page.setViewportSize({ width: 1440, height: 1000 })
  await button(page, '登录').click()
  await login(page, 'reviewer')
  await button(page, '账号菜单').click()
  await page.getByText('内容管理', { exact: true }).click()
  const admin = dialogs(page).filter({ has: heading(page, '内容管理') })
  await admin.getByText(fixtureTitle, { exact: true }).first().waitFor()
  await button(admin, '隐藏并结案').first().click()
  await admin.getByLabel('隐藏并结案的处理理由').fill('验收：验证隐藏后公开入口不可见。')
  await button(admin, '确认隐藏并结案').click()
  await admin.getByText('暂无待处理举报').waitFor()
  await admin.getByRole('tab', { name: '处理记录' }).click()
  await button(admin, '恢复内容').first().click()
  await admin.getByLabel('恢复内容的处理理由').fill('验收：恢复临时线索。')
  await button(admin, '确认恢复内容').click()
  await admin.getByRole('tab', { name: '匹配评测' }).click()
  await button(admin, '运行规则评测').click()
  await admin.getByText(/campus-zh-fixtures-v1/).waitFor()
  await noOverflow(page)
  await screenshot(page, 'phase3-desktop-evaluation')
  await button(admin, '关闭内容管理').click()
  await page.getByRole('tab', { name: '个人中心' }).filter({ visible: true }).click()
  await page.getByLabel('显示主题').click()
  await page.getByText('深色', { exact: true }).last().click()
  await page.getByRole('tab', { name: '发现线索' }).click()
  await page.locator('.sg-clue').first().waitFor()
  await screenshot(page, 'phase3-desktop-dark')
  await page.goto(`${origin}/#/big-task01`)
  await page.locator('.sg-layout').waitFor({ state: 'detached' })
  assert.equal(await page.locator('.sg-theme').count(), 0)
}

async function main() {
  fs.mkdirSync(output, { recursive: true })
  const profile = path.join(repo, 'xhl_project', 'dist', `browser-${randomUUID()}`)
  const ctx = await chromium.launchPersistentContext(profile, {
    channel: 'chrome',
    reducedMotion: 'reduce',
  })
  try {
    const page = ctx.pages()[0]
    const failures = []
    page.setDefaultTimeout(12000)
    page.on('pageerror', (error) => failures.push(error.message))
    if (baseline) {
      for (const width of [390, 1440]) {
        await page.setViewportSize({ width, height: width === 390 ? 844 : 1000 })
        await page.goto(`${baseline}/#/big-task03`)
        await page.getByText(fixtureTitle, { exact: true }).first().waitFor()
        await screenshot(page, `phase2-discovery-${width}`)
      }
    }
    for (const width of [360, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: width <= 768 ? 844 : 1000 })
      await page.goto(discover)
      await heading(page, fixtureTitle).waitFor()
      await noOverflow(page)
      await screenshot(page, `phase3-discovery-${width}`)
    }
    await page.setViewportSize({ width: 390, height: 844 })
    await button(page, '地图').click()
    await button(page, '列表').waitFor()
    await page
      .getByText('正在加载地图…', { exact: true })
      .waitFor({ state: 'hidden', timeout: 16000 })
    await noOverflow(page)
    await screenshot(page, 'phase3-mobile-map')
    await button(page, '列表').click()
    const search = page.getByLabel('搜索物品、地点或描述')
    await search.fill('无匹配记录·阶段三')
    await page.getByText('没有符合条件的线索', { exact: true }).waitFor()
    await screenshot(page, 'phase3-mobile-empty')
    await page.route('**/items/?*', (route) => route.abort('failed'))
    await search.fill('校园卡')
    await button(page, '重试').waitFor()
    await screenshot(page, 'phase3-mobile-error')
    await page.unroute('**/items/?*')
    await button(page, '重试').click()
    await heading(page, fixtureTitle).waitFor()
    await visitorFlow(page)
    await ownerFlow(page)
    await administratorFlow(page)
    assert.deepEqual(failures, [])
    console.log(
      'PASS: responsive discovery, login return, multi-image publishing, comment, report, matching, notifications, moderation, evaluation and theme isolation',
    )
  } finally {
    await ctx.close()
  }
}

main().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
