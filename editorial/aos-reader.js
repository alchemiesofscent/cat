/* CMG viewer adaptations from 96978bf5e5ca448376184d9bc6de122e54e0286d.
 * Applies to the older adapted helpers identified in site/assets/vendor/NOTICE.md;
 * the round-9 gesture port is our own CMG Viewer code (see NOTICE.md).
 * MIT License
 *
 * Copyright (c) 2026 Sean Coughlin
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 */
// AoS Recipe Reader, website/recipe-reader-w73 @ e7a241ce. See editorial/README.md.
const AoSReader = (() => {
  'use strict';
  const labelText = value => typeof value === 'string' ? value : Array.isArray(value) ? [...new Set(value.map(labelText))].join(' ') : value && typeof value === 'object' ? labelText(value['@value'] || Object.values(value).flat()) : '';
  // Strip source label prefixes only for an unambiguous numbered recto/verso.
  const pageLabel = label => (label || "").trim().match(/^(?:\p{L}+\.?\s*:\s*|fol\.\s*)(\d+[rv])$/iu)?.[1] || label;
  function manifestPages(data, witness) {
    const v3 = Array.isArray(data.items);
    const canvases = v3 ? data.items : data.sequences?.[0]?.canvases;
    if (!canvases?.length) throw new Error('Empty manifest');
    const pages = canvases.map((canvas, index) => {
      let body = v3 ? canvas.items?.[0]?.items?.[0]?.body : canvas.images?.[0]?.resource;
      if (Array.isArray(body)) body = body[0];
      if (body?.type === 'Choice' || body?.['@type'] === 'oa:Choice') body = body.items?.[0] || body.default;
      const thumbnail = Array.isArray(canvas.thumbnail) ? canvas.thumbnail[0] : canvas.thumbnail;
      let service = body?.service;
      if (Array.isArray(service)) service = service.find(s => /ImageService|image\/.*\/context/.test(s.type || s['@context'] || '')) || service[0];
      const imageService = service?.id || service?.['@id'];
      const offset = witness.imageSource.scanPageOffset;
      const printed = Number.isInteger(offset) && index + 1 > offset ? String(index + 1 - offset) : null;
      const rawLabel = labelText(v3 && typeof canvas.label === 'object' && canvas.label ?
        (canvas.label.en || canvas.label.fr || Object.values(canvas.label)[0]) : canvas.label);
      return {index, id: canvas.id || canvas['@id'], rawLabel, label: printed || rawLabel || `Scan ${index + 1}`,
        behavior: [].concat(canvas.behavior || canvas.viewingHint || []),
        sourceUrl: canvas.homepage?.[0]?.id || canvas.homepage?.id || canvas.seeAlso?.[0]?.id || null,
        imageService, url: body?.id || body?.['@id'], width: Number(canvas.width || body?.width) || null,
        height: Number(canvas.height || body?.height) || null,
        thumb: (typeof thumbnail === 'string' ? thumbnail : thumbnail?.id || thumbnail?.['@id'] || thumbnail?.url || thumbnail?.href) || (imageService ? `${imageService}/full/80,/0/default.jpg` : null)};
    });
    if (!pages.some(p=>p.imageService || p.url)) throw new Error('No images in manifest');
    return pages;
  }
function resolvePageEntry(value, pages, currentIndex, labelOf = page => pageLabel(page.label)) {
  const requested = String(value).trim();
  const scan = requested.match(/^scan\s+(\d+)$/i);
  if (scan) {
    const index = Number(scan[1]) - 1;
    return index >= 0 && index < pages.length ? index : null;
  }
  const matches = pages.map((page, index) => page && ({ index, label: labelOf(page).toLocaleLowerCase(), raw: (page.rawLabel || page.label)?.toLocaleLowerCase() }))
    .filter(entry => entry && entry.label && (entry.label === requested.toLocaleLowerCase() || entry.raw === requested.toLocaleLowerCase())).map(entry => entry.index);
  if (matches.includes(currentIndex)) return currentIndex;
  if (matches.length) return matches.reduce((nearest, index) =>
    Math.abs(index - currentIndex) < Math.abs(nearest - currentIndex) ? index : nearest, matches[0]);
  if (!/^\d+$/.test(requested)) return null;
  const number = Number(requested);
  const source = pages.findIndex(page => page.order === number);
  return source >= 0 ? source : (pages[number - 1] ? number - 1 : null);
}

  return {manifestPages,pageLabel,resolvePageEntry};
})();
