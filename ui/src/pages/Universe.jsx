/**
 * Universe.jsx -- retired as a separate page (D-UNIVERSE-HUB-001, 2026-12-27).
 *
 * The Universe view (every ticker through the three lenses) now lives on the Pinnacle Hub, one verified page
 * for all products. This product's copy had drifted from it (old Buy/Avoid wording, no flag detail, a typed
 * ticker count), so /universe sends visitors to the Hub page. The route and menu entry stay so old links work.
 */
import { useEffect } from 'react'
import NavBar from '../components/NavBar'
import RaqaFooter from '../components/RaqaFooter'

export const HUB_UNIVERSE_URL = 'https://platform.pinnacletranscore.com/universe'

export default function Universe() {
  useEffect(() => { window.location.replace(HUB_UNIVERSE_URL) }, [])
  return (
    <div style={{ minHeight: '100vh', background: 'var(--navy-900)', color: 'var(--text-primary)' }}>
      <NavBar subtitle="Universe" />
      <div style={{ maxWidth: 640, margin: '0 auto', padding: '72px 24px', textAlign: 'center' }}>
        <p style={{ fontSize: 15, lineHeight: 1.6, color: 'var(--text-secondary)' }}>
          The Universe view is on the Pinnacle Hub.{' '}
          <a href={HUB_UNIVERSE_URL} style={{ color: 'var(--red)' }}>Open it here</a>.
        </p>
      </div>
      <RaqaFooter />
    </div>
  )
}
