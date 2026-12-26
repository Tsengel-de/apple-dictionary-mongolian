import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { analyze } from '@gege-mn/gege-converter';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

const tsevelPath = path.join(rootDir, 'data', 'tsevel', 'monmon.txt');
const outputPath = path.join(rootDir, 'data', 'bichig_mapping.json');

const VOWEL_RE = /[аэиоөуүяеёюый]$/i;

function harmonicVowel(word) {
    const w = word.toLowerCase();
    for (let i = w.length - 1; i >= 0; i--) {
        const ch = w[i];
        if ('оё'.includes(ch)) return 'о';
        if (ch === 'ө') return 'ө';
        if ('ауяю'.includes(ch)) return 'а';
        if ('эүе'.includes(ch)) return 'э';
    }
    return 'э';
}

function expandHiddenN(rawHeadword) {
    const out = new Set();
    const cleaned = rawHeadword.replace(/\s+(?:[iIvVxX]+|\d+)$/, '').trim();
    if (!cleaned) return out;

    const m = cleaned.match(/^(.+?)\s*\(([^)]+)\)\s*$/);
    if (m) {
        const base = m[1].trim();
        const inner = m[2].trim();
        if (base) out.add(base);
        if (inner.length >= 3) {
            out.add(inner);
        } else if (inner === 'н') {
            if (base.endsWith('н')) out.add(base);
            else if (VOWEL_RE.test(base)) out.add(base + 'н');
            else out.add(base + harmonicVowel(base) + 'н');
        } else if (inner) {
            out.add(base + inner);
        }
    } else {
        out.add(cleaned);
    }
    return out;
}

console.log('[*] Reading Tsevel dictionary entries...');
const raw = fs.readFileSync(tsevelPath);
const parts = raw.toString('utf-8').split('\0');

const uniqueWords = new Set();
for (let i = 0; i < parts.length - 1; i += 2) {
    const rawWord = parts[i].trim();
    if (!rawWord) continue;

    for (const form of expandHiddenN(rawWord)) {
        uniqueWords.add(form);
    }

    const subParts = rawWord.split(/[,/]/);
    for (const p of subParts) {
        for (const form of expandHiddenN(p.trim())) {
            uniqueWords.add(form);
        }
    }
}

console.log(`[+] Found ${uniqueWords.size.toLocaleString()} unique Mongolian words to convert.`);

const mapping = {};
let convertedCount = 0;
const t0 = Date.now();

for (const word of uniqueWords) {
    if (!/^[\u0400-\u04FF\u0500-\u052F\-]+$/.test(word)) continue;

    try {
        const res = analyze(word);
        const topCandidate = res[0]?.candidates?.[0];
        if (topCandidate && topCandidate.script) {
            mapping[word] = {
                s: topCandidate.script,
                g: topCandidate.classical || ''
            };
            convertedCount++;
        }
    } catch {
        // Skip unconvertible tokens
    }
}

const elapsedSec = ((Date.now() - t0) / 1000).toFixed(1);
console.log(`[+] Successfully converted ${convertedCount.toLocaleString()} words in ${elapsedSec}s.`);

fs.writeFileSync(outputPath, JSON.stringify(mapping));
const fileSizeMB = (fs.statSync(outputPath).size / (1024 * 1024)).toFixed(2);
console.log(`[+] Wrote base mapping to ${outputPath} (${fileSizeMB} MB)`);
