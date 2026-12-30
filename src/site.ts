const theme = document.querySelector<HTMLSelectElement>('#theme')!
const root = document.documentElement
theme.value = root.style.colorScheme || 'system'
theme.onchange = () => {
  root.style.colorScheme = theme.value === 'system' ? '' : theme.value
  try { localStorage.setItem('mingTheme',theme.value) } catch {}
}
const language = document.querySelector<HTMLAnchorElement>('#language')!
language.onclick = () => { language.hash = location.hash }

// A fragment on <details> scrolls to its summary but does not expand it.
function openGuide(hash: string) {
  const guide = document.getElementById(hash.slice(1))
  if (guide instanceof HTMLDetailsElement) guide.open = true
}
openGuide(location.hash)
window.addEventListener('hashchange', () => openGuide(location.hash))
document.querySelectorAll<HTMLAnchorElement>('#plans a[href^="#"], #whats-new a[href^="#"]').forEach(link => {
  link.onclick = () => openGuide(link.hash)
})

const buttons = document.querySelectorAll('.switch button')
buttons.forEach(button => button.addEventListener('click', () => {
  buttons.forEach(item => {
    item.setAttribute('aria-pressed', String(item === button))
    document.getElementById(item.getAttribute('aria-controls')!)!.hidden = item !== button
  })
}))

const product = '720c5505-1636-4263-b218-f66a8863851a'
const english = root.lang === 'en'
const command = document.getElementById('docker-command')!
const config = document.getElementById('docker-env')!
const feedback = document.querySelector('#docker [role=status]')!
const original = command.textContent!
const registries = document.querySelectorAll<HTMLInputElement>('input[name="registry"]')
for (const radio of registries) {
  const select = () => {
    command.textContent = original.replace(registries[0].value, radio.value)
    config.textContent = `MINGHUB_IMAGE=${radio.value}`
    feedback.textContent = ''
  }
  radio.addEventListener('change', select)
  if (radio.checked) select()
}
let timer: number
async function copyCommand() {
  const text = command.textContent!
  try {
    await navigator.clipboard.writeText(text)
    if (text !== command.textContent) return
    feedback.textContent = english ? 'Copied' : '已复制'
  } catch {
    if (text !== command.textContent) return
    window.getSelection()?.selectAllChildren(command)
    feedback.textContent = english ? 'Copy manually' : '请手动复制'
  }
  clearTimeout(timer)
  timer = window.setTimeout(() => feedback.textContent = '', 2200)
}
if ('CommandEvent' in window) command.addEventListener('command', copyCommand)
else document.querySelector('#docker button')!.addEventListener('click', copyCommand)

const money = new Intl.NumberFormat(root.lang,{style:'currency', currency:'CNY', minimumFractionDigits:0})
function amount(cents:number) {
  if (!Number.isSafeInteger(cents) || cents < 0) throw Error('Invalid price')
  return money.format(cents/100)
}
async function prices() {
  const response = await fetch(`https://store.czyt.eu.org/api/products/${product}`,{
    credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store',signal:AbortSignal.timeout(8000)
  })
  if (!response.ok) return
  const catalog = await response.json()
  if (catalog.mode !== 'production' || !Array.isArray(catalog.items)) return
  for (const {sku,total,renewTotal} of catalog.items) {
    if (sku?.product !== product || !sku.enabled || sku.days !== 365 || ![2,3].includes(sku.tier)) continue
    const output = document.querySelector<HTMLOutputElement>(`output[data-tier="${sku.tier}"]`)!
    output.value = english ? `${amount(total)} / year · Renew ${amount(renewTotal)}` : `${amount(total)} / 年 · 续费 ${amount(renewTotal)}`
  }
}
prices().catch(() => {})
