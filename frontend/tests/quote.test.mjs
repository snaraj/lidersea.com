import assert from 'node:assert/strict';
import test from 'node:test';
import { prepareQuote, services } from '../src/quote.ts';

const fields = { name: 'Fixture visitor', email: 'visitor@example.test', phone: '', location: 'Fixture marina', service: 'Fiberglass repair', details: 'Repair the deck beside the hatch.', reference: '' };

test('a quote prepares an email to the business, with visitor details in the body', () => {
  const url = new URL(prepareQuote(fields));
  assert.equal(url.protocol, 'mailto:');
  assert.equal(url.pathname, 'Lidersea@gmail.com');
  assert.deepEqual([...url.searchParams.keys()], ['subject', 'body']);
  assert.equal(url.searchParams.get('subject'), 'Project inquiry — Fiberglass repair');
  assert.equal(url.searchParams.get('body'), 'Name: Fixture visitor\nEmail: visitor@example.test\nProject location: Fixture marina\nType of work: Fiberglass repair\n\nRepair the deck beside the hatch.');
});

test('every advertised service can prepare an email', () => {
  for (const service of services) assert.ok(prepareQuote({ ...fields, service }).startsWith('mailto:'));
});

test('optional phone and gallery context follow the visitor into the email', () => {
  const url = new URL(prepareQuote({ ...fields, phone: '555-0100', reference: 'Fixture gallery' }));
  assert.match(url.searchParams.get('body'), /Phone: 555-0100/);
  assert.match(url.searchParams.get('body'), /Reference gallery: Fixture gallery/);
});

test('reserved characters and multiline text cannot add email headers or URL parameters', () => {
  const details = 'A&B? #deck\ncc=other@example.test\nA fresh coat — please.';
  const url = new URL(prepareQuote({ ...fields, details }));
  assert.deepEqual([...url.searchParams.keys()], ['subject', 'body']);
  assert.ok(url.searchParams.get('body').endsWith(details));
  assert.equal(url.hash, '');
});

test('blank required fields, malformed email and unknown work types are refused', () => {
  for (const key of ['name', 'email', 'location', 'service', 'details']) assert.throws(() => prepareQuote({ ...fields, [key]: '  ' }));
  for (const email of ['visitor', 'visitor@', 'a b@example.test', 'visitor@example.test\ncc=other@example.test']) assert.throws(() => prepareQuote({ ...fields, email }));
  assert.throws(() => prepareQuote({ ...fields, service: 'Unknown work' }));
});

test('length limits accept the boundary and reject oversized input without silent truncation', () => {
  for (const [key, limit] of [['name', 100], ['phone', 40], ['location', 160], ['details', 1500], ['reference', 160]]) {
    assert.ok(prepareQuote({ ...fields, [key]: 'x'.repeat(limit) }));
    assert.throws(() => prepareQuote({ ...fields, [key]: 'x'.repeat(limit + 1) }));
  }
  assert.throws(() => prepareQuote({ ...fields, email: 'x'.repeat(250) + '@example.test' }));
  assert.throws(() => prepareQuote({ ...fields, name: null }));
});

test('surrounding whitespace is removed and empty optional values stay absent', () => {
  const body = new URL(prepareQuote({ ...fields, name: '  Fixture visitor  ', phone: ' ', reference: ' ' })).searchParams.get('body');
  assert.ok(body.startsWith('Name: Fixture visitor\n'));
  assert.doesNotMatch(body, /Phone:|Reference gallery:/);
});
