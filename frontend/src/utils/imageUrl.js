/**
 * Resolve a product image to a URL.
 *
 * Priority:
 *  1. If the API already returned a full URL (thumbnail_url / url), use it.
 *  2. If the path matches a file we bundled into /public/media/products/, use that.
 *  3. Fall back to the backend media URL (works in local dev when backend is running).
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

const API_BASE = import.meta.env.VITE_API_URL
  ? import.meta.env.VITE_API_URL.replace(/\/api\/?$/, '')
  : 'http://localhost:8000';

/**
 * @param {string|null|undefined} fullUrl  - thumbnail_url / url from the API (may be null)
 * @param {string|null|undefined} path     - thumbnail / image_path from the API (e.g. "products/product_2_v2.jpg")
 * @returns {string|null}
 */
export function getImageUrl(fullUrl, path) {
  // 1. Full URL from API
  if (fullUrl && fullUrl.startsWith('http')) return fullUrl;

  if (path) {
    // Strip any leading "products/" prefix to get the filename
    const filename = path.replace(/^products\//, '');

    // 2. Bundled local copy
    if (LOCAL_PRODUCTS.has(filename)) {
      return `/media/products/${filename}`;
    }

    // 3. Backend fallback
    return `${API_BASE}/media/${path}`;
  }

  return null;
}
