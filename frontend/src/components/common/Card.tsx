import { ReactNode } from 'react'

interface CardProps {
  children: ReactNode
  title?: string
  subtitle?: string
  className?: string
  headerActions?: ReactNode
}

const Card = ({ children, title, subtitle, className = '', headerActions }: CardProps) => {
  return (
    <div className={`bg-surface rounded-lg shadow-card p-6 ${className}`}>
      {(title || subtitle || headerActions) && (
        <div className="mb-4 flex items-start justify-between">
          <div>
            {title && (
              <h3 className="text-xl font-semibold text-textPrimary">{title}</h3>
            )}
            {subtitle && (
              <p className="mt-1 text-sm text-textSecondary">{subtitle}</p>
            )}
          </div>
          {headerActions && (
            <div className="flex items-center space-x-2">
              {headerActions}
            </div>
          )}
        </div>
      )}
      <div>{children}</div>
    </div>
  )
}

export default Card




