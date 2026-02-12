import { Link } from 'react-router-dom'
import { Button } from '@/components/common'

const NotFound = () => {
  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="text-center">
        <h1 className="text-6xl font-bold text-textPrimary mb-4">404</h1>
        <h2 className="text-2xl font-semibold text-textSecondary mb-4">Page Not Found</h2>
        <p className="text-textSecondary mb-8">
          The page you're looking for doesn't exist or has been moved.
        </p>
        <Link to="/">
          <Button variant="primary">Go Home</Button>
        </Link>
      </div>
    </div>
  )
}

export default NotFound

