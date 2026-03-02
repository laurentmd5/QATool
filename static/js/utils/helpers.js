/* ─────────────────────────────────────────────────────────────────────────── */
/* Helper Functions & Utilities                                                */
/* ─────────────────────────────────────────────────────────────────────────── */

export function escHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

export function formatDate(date) {
  return new Date(date).toLocaleString('fr-FR');
}

export function formatMs(ms) {
  return ms + 'ms';
}

export function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export function debounce(func, delay) {
  let timeout;
  return function (...args) {
    clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), delay);
  };
}

export function query(selector) {
  return document.querySelector(selector);
}

export function queryAll(selector) {
  return Array.from(document.querySelectorAll(selector));
}

export function addClass(el, className) {
  if (el) el.classList.add(className);
}

export function removeClass(el, className) {
  if (el) el.classList.remove(className);
}

export function toggleClass(el, className) {
  if (el) el.classList.toggle(className);
}

export function setAttr(el, key, value) {
  if (el) el.setAttribute(key, value);
}

export function getAttr(el, key) {
  return el ? el.getAttribute(key) : null;
}

export function setText(el, text) {
  if (el) el.textContent = text;
}

export function setHtml(el, html) {
  if (el) el.innerHTML = html;
}

export function show(el) {
  if (el) el.style.display = '';
}

export function hide(el) {
  if (el) el.style.display = 'none';
}

export function on(el, event, handler) {
  if (el) el.addEventListener(event, handler);
}

export function off(el, event, handler) {
  if (el) el.removeEventListener(event, handler);
}
