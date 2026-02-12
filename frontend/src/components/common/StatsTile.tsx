import { ReactNode } from 'react'

interface StatsTileProps {
  title?: string
  label?: string
  value: string | number
  icon?: ReactNode
  trend?: {
    value: number
    isPositive: boolean
  }
  accentColor?: string
  className?: string
}

const StatsTile = ({ title, label, value, icon, trend, className = '' }: StatsTileProps) => {
  const displayLabel = label || title || ''
  return (
    <div className={`bg-surface rounded-lg p-6 border border-border ${className}`}>
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-medium text-textSecondary">{displayLabel}</h3>
        {icon && <div className="text-textSecondary">{icon}</div>}
      </div>
      <div className="flex items-baseline gap-2">
        <p className="text-2xl font-bold text-textPrimary">{value}</p>
        {trend && (
          <span
            className={`text-sm font-medium ${
              trend.isPositive ? 'text-green-500' : 'text-red-500'
            }`}
          >
            {trend.isPositive ? '+' : ''}
            {trend.value}%
          </span>
        )}
      </div>
    </div>
  )
}

export default StatsTile

