// Reads apps as JSON on stdin, builds each with the real Express, sends the requests, prints who answered.
// Usage: node oracle_express.mjs <folder holding node_modules/express>. Handlers are dummies: no project code runs.
import { createRequire } from 'node:module'
import { join } from 'node:path'
import http from 'node:http'

const require = createRequire(join(process.argv[2], 'x.js'))
const express = require('express')

const build = (items, router) => {
  for (const item of items) {
    if (item.items) router.use(item.path || '/', build(item.items, express.Router()))
    else router[item.method === 'ANY' ? 'all' : item.method.toLowerCase()](item.path || '/', (q, s) => s.send(item.id))
  }
  return router
}
const ask = (port, [method, path]) =>
  new Promise((done, fail) => {
    const request = http.request({ port, host: '127.0.0.1', method, path, agent: false }, (reply) => {
      let body = ''
      reply.on('data', (d) => (body += d)).on('end', () => done(reply.statusCode === 200 ? body : null))
    })
    request.on('error', fail).end()
  })

let text = ''
for await (const chunk of process.stdin) text += chunk
const results = []
for (const { items, requests } of JSON.parse(text)) {
  const server = http.createServer(build(items, express())).listen(0, '127.0.0.1')
  await new Promise((r) => server.once('listening', r))
  const answers = []
  for (const request of requests) answers.push(await ask(server.address().port, request))
  results.push(answers)
  server.close()
}
console.log(JSON.stringify(results))
