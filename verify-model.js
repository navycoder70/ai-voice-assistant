import {classify} from './web/infer.js'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const m=JSON.parse(fs.readFileSync('web/intent.json'))
for(const row of m.result.trace)assert.equal(classify(row.query,m),row.prediction)
assert.equal(classify('unrelated xyz 123',m),null)
assert.equal(classify('son 12 haftada satışları düşen mağazaları analiz et',m),'sales')
console.log('Parity confirmed')
