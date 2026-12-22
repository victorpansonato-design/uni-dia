import { defineConfig, type Connect } from 'vite'
import { existsSync } from 'node:fs'

// Respond before SPA fallback in both development and local build previews.
function optionalRoom(server: { middlewares: Connect.Server }, root: string) {
  server.middlewares.use('/assets/room/manifest.json', (_, response, next) => {
    if (existsSync(root + '/assets/room/manifest.json')) return next()
    response.writeHead(204).end()
  })
}

export default defineConfig({
  base: './',
  plugins: [{
    name: 'optional-room',
    configureServer(server) { optionalRoom(server, server.config.publicDir) },
    configurePreviewServer(server) { optionalRoom(server, server.config.build.outDir) },
  }],
})
