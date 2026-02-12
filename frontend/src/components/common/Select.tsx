import { SelectHTMLAttributes, forwardRef } from 'react'

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string
  error?: string
  helperText?: string
  options: { value: string; label: string }[]
  placeholder?: string
}

const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, error, helperText, options, className = '', ...props }, ref) => {
    const selectStyles = `
      w-full px-4 py-3 bg-surface border rounded-md
      focus:outline-none focus:ring-2 focus:ring-primary focus:border-primary
      disabled:bg-surfaceAlt disabled:cursor-not-allowed
      transition-all duration-200
      ${error ? 'border-danger focus:ring-danger' : 'border-border'}
      ${className}
    `

    return (
      <div className="w-full">
        {label && (
          <label className="block text-sm font-semibold text-textPrimary mb-2">
            {label}
            {props.required && <span className="text-danger ml-1">*</span>}
          </label>
        )}
        <select
          ref={ref}
          className={selectStyles}
          {...props}
        >
          {props.placeholder && (
            <option value="" disabled>
              {props.placeholder}
            </option>
          )}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        {error && (
          <p className="mt-1 text-sm text-danger">{error}</p>
        )}
        {helperText && !error && (
          <p className="mt-1 text-sm text-textSecondary">{helperText}</p>
        )}
      </div>
    )
  }
)

Select.displayName = 'Select'

export default Select

