import express from 'express'
import { readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { renderPage } from './dist/server/entry-server.js'

const template = await readFile(new URL('./dist/client/index.html', import.meta.url), 'utf8')
const home = new URL('./dist/client/home.html', import.meta.url)

function documentWith(markup) {
  return template.replace('<!--app-html-->', () => markup)
}

if (process.argv.includes('--prerender')) {
  await writeFile(home, documentWith(await renderPage()))
} else {
  const app = express()
  const apiBaseUrl = process.env.API_BASE_URL || 'http://localhost:8000'
  app.use('/assets', express.static(fileURLToPath(new URL('./dist/client/assets', import.meta.url))))
  app.get('/', (_req, res) => res.sendFile(fileURLToPath(home)))
  app.get('/busca', async (req, res) => {
    const params = new URL(req.originalUrl, 'http://localhost').searchParams
    res.set('Cache-Control', 'no-store').send(documentWith(await renderPage(params, apiBaseUrl)))
  })
  app.listen(Number(process.env.PORT || '4173'), '0.0.0.0')
}
