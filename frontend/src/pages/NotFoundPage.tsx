import { AppLink } from '../components/AppLink'

export function NotFoundPage() {
  return (
    <div className="page">
      <div className="page-card">
        <p className="eyebrow">404</p>
        <h2>Page not found</h2>
        <p className="panel-intro">That address does not match a shelf or book in this library.</p>
        <p>
          <AppLink to="/" className="button button--primary">
            Back to library
          </AppLink>
        </p>
      </div>
    </div>
  )
}
