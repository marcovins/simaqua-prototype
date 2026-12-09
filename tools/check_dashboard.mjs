import fs from 'node:fs';

const source = fs.readFileSync(new URL('../include/simaqua/Dashboard.h', import.meta.url), 'utf8');
const required = [
  '<meta name="viewport"',
  'id="volume"',
  'id="level"',
  'id="pumpOn"',
  'id="consumed"',
  'id="alert"',
  "fetch('/api/status'",
  "fetch('/api/pump'",
  '@media(max-width:480px)',
];

let failures = 0;
for (const token of required) {
  if (!source.includes(token)) {
    console.error(`Dashboard sem o trecho obrigatório: ${token}`);
    failures += 1;
  }
}
if (source.includes('http://') || source.includes('https://')) {
  console.error('Dashboard não deve depender de recursos externos.');
  failures += 1;
}
if (failures) process.exit(1);
console.log('Dashboard embarcado passou nas verificações estáticas.');
