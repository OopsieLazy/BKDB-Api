/**
 * Upgrade provider cover URLs for crisp on-screen display without changing the
 * stored cover_url value. Open Library thumbnails can use -S/-M suffixes, and
 * Google Books API thumbnails default to zoom=1 (~128 px), which looks blurry
 * once covers are shown poster-sized in the catalogue and wheel.
 */
export function sharpCoverUrl(url: string | null | undefined): string | null {
  if (!url) return null
  let result = url.trim()
  if (!result) return null
  if (result.startsWith('http://')) {
    result = `https://${result.slice('http://'.length)}`
  }
  // Open Library cover size suffixes: S/M are small/medium; L is large.
  result = result.replace(/-[SM]\.jpg(\?.*)?$/i, '-L.jpg$1')
  if (/google\.com\/books\/content/i.test(result)) {
    if (/([?&])zoom=[12](&|$)/i.test(result)) {
      result = result.replace(/([?&])zoom=[12](&|$)/i, '$1zoom=3$2')
    } else if (!/([?&])zoom=\d+/i.test(result)) {
      result += `${result.includes('?') ? '&' : '?'}zoom=3`
    }
  }
  return result
}
