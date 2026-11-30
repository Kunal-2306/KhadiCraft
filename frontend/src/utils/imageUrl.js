/**
 * Resolve a product image to a URL.
 *
 * Priority:
 *  1. Extract the filename from any URL or path.
 *  2. If the filename matches a bundled file in /public/media/products/, use that.
 *  3. Fall back to the original full URL (works if backend serves media).
 *  4. Fall back to backend media URL constructed from path.
 */

const LOCAL_PRODUCTS = new Set([
  'product_2_v2.jpg',
  'product_3_v2.jpg',
  'product_4_v2.jpg',
  'product_5_v2.jpg',
  'product_6_v2.jpg',
  'product_7_v2.jpg',
  'product_8_v2.jpg',
  'product_9_v2.jpg',
  'product_10_v2.jpg',
  'product_11_v2.jpg',
  'product_12_v2.jpg',
  'product_13_v2.jpg',
  'product_14_v2.jpg',
  'product_15_v2.jpg',
  'product_16_v2.jpg',
  'product_17_v2.jpg',
  'product_18_v2.jpg',
  'product_19_v2.jpg',
  'product_20_v2.jpg',
  'product_21_v2.jpg',
]);

/**
 * Extract just the filename from a full URL or relative path.
 * e.g. "https://host/media/products/product_2_v2.jpg" → "product_2_v2.jpg"
 * e.g. "products/product_2_v2.jpg" → "product_2_v2.jpg"
 */
function extractFilename(urlOrPath) {
  if (!urlOrPath) return null;
  // Get the last segment after the final slash
  const parts = urlOrPath.split('/');
  return parts[parts.length - 1] || null;
}

/**
 * @param {string|null|undefined} fullUrl  - thumbnail_url from the API (may be a full http URL)
 * @param {string|null|undefined} path     - thumbnail / image_path from the API (relative path)
 * @returns {string|null}
 */
export function getImageUrl(fullUrl, path) {
  // Try to get the filename from either source
  const filename = extractFilename(fullUrl) || extractFilename(path);

  if (filename && LOCAL_PRODUCTS.has(filename)) {
    // Always prefer the bundled local copy — works without backend
    return `/media/products/${filename}`;
  }

  // No bundled copy — use whatever the API gave us
  if (fullUrl && fullUrl.startsWith('http')) return fullUrl;

  if (path) {
    const API_BASE = import.meta.env.VITE_API_URL
      ? import.meta.env.VITE_API_URL.replace(/\/api\/?$/, '')
      : 'http://localhost:8000';
    return `${API_BASE}/media/${path}`;
  }

  return null;
}
