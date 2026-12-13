import { chromium } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const root = path.resolve('../')
const evidence = path.join(root, 'docs', 'dataset_evidence')
const shots = path.join(evidence, 'screenshots')
fs.mkdirSync(shots, { recursive: true })
const resultsFile = process.argv[2] || 'live_results.json'
const prefix = process.argv[3] || ''
const results = JSON.parse(fs.readFileSync(path.join(evidence, resultsFile), 'utf8'))
const pairs = JSON.parse(fs.readFileSync(path.join(root, 'DocuFlow_Test_Dataset', 'cross_verification_expected.json'), 'utf8'))
const browser = await chromium.launch()

async function newPage() {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 })
  await page.goto('http://localhost:5173/#documents')
  return page
}

for (const [file, run] of Object.entries(results)) {
  if (!run.document_id) continue
  const number = path.basename(file).slice(0, 2)
  const filename = path.basename(file)
  const page = await newPage()
  try {
    await page.getByLabel('Search documents').fill(filename)
    await page.locator('.file-name').filter({ hasText: filename }).first().click()
    await page.getByRole('button', { name: 'History & all invoices' }).click()
    await page.getByRole('heading', { name: filename, exact: true }).waitFor()
    await page.screenshot({ path: path.join(shots, `${prefix}${number}_fields.png`), fullPage: true })
    const count = run.document?.invoices?.length ?? 0
    if (count > 1) {
      for (let index = 1; index < count; index++) {
        await page.getByLabel('Invoice record').selectOption(String(index))
        await page.screenshot({ path: path.join(shots, `${prefix}${number}_invoice_${index + 1}.png`), fullPage: true })
      }
    }
    if (Number(number) >= 19 && Number(number) <= 25) {
      await page.getByRole('button', { name: 'Validation', exact: true }).click()
      await page.screenshot({ path: path.join(shots, `${prefix}${number}_validation.png`), fullPage: true })
    }
    console.log(`${number}: captured`)
  } catch (error) {
    console.log(`${number}: screenshot failed: ${error.message}`)
  } finally {
    await page.close()
  }
}

if (!prefix) {
  const page = await newPage()
  await page.getByRole('button', { name: 'Upload', exact: true }).click()
  await page.locator('input[type="file"]').setInputFiles(path.join(root, 'DocuFlow_Test_Dataset', '08_invalid_documents', '26_unsupported.txt'))
  await page.screenshot({ path: path.join(shots, '26_rejected_upload.png'), fullPage: true })
  await page.close()
}

for (const [index, pair] of (prefix ? [] : pairs).entries()) {
  const a = results[pair.source]?.document_id
  const b = results[pair.reference]?.document_id
  if (!a || !b) continue
  const page = await newPage()
  await page.getByRole('button', { name: 'Cross-verification' }).click()
  await page.getByLabel('Source document').selectOption(a)
  await page.getByLabel('Reference document').selectOption(b)
  await page.getByRole('button', { name: 'Compare documents' }).click()
  await page.screenshot({ path: path.join(shots, `compare_${index + 1}.png`), fullPage: true })
  console.log(`compare_${index + 1}: captured`)
  await page.close()
}

await browser.close()
