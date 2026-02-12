import { ReactNode } from 'react'

interface TableProps {
  children: ReactNode
  className?: string
}

interface TableHeaderProps {
  children: ReactNode
  className?: string
}

interface TableRowProps {
  children: ReactNode
  className?: string
  onClick?: () => void
}

interface TableCellProps {
  children: ReactNode
  className?: string
  align?: 'left' | 'center' | 'right'
}

const Table = ({ children, className = '' }: TableProps) => {
  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className={`min-w-full divide-y divide-border ${className}`}>
        {children}
      </table>
    </div>
  )
}

const TableHeader = ({ children, className = '' }: TableHeaderProps) => {
  return (
    <thead className={`bg-surfaceAlt ${className}`}>
      {children}
    </thead>
  )
}

const TableRow = ({ children, className = '', onClick }: TableRowProps) => {
  return (
    <tr
      className={`${onClick ? 'cursor-pointer hover:bg-surfaceAlt transition-colors' : ''} border-b border-border ${className}`}
      onClick={onClick}
    >
      {children}
    </tr>
  )
}

const TableHead = ({ children, className = '', align = 'left' }: TableCellProps) => {
  const alignStyles = {
    left: 'text-left',
    center: 'text-center',
    right: 'text-right',
  }
  
  return (
    <th
      className={`px-6 py-3 text-xs font-semibold text-textSecondary uppercase tracking-wider ${alignStyles[align]} ${className}`}
    >
      {children}
    </th>
  )
}

const TableCell = ({ children, className = '', align = 'left' }: TableCellProps) => {
  const alignStyles = {
    left: 'text-left',
    center: 'text-center',
    right: 'text-right',
  }
  
  return (
    <td
      className={`px-6 py-4 whitespace-nowrap text-sm text-textPrimary font-medium ${alignStyles[align]} ${className}`}
    >
      {children}
    </td>
  )
}

const TableBody = ({ children, className = '' }: { children: ReactNode; className?: string }) => {
  return (
    <tbody className={`bg-surface divide-y divide-border ${className}`}>
      {children}
    </tbody>
  )
}

Table.Header = TableHeader
Table.Row = TableRow
Table.Head = TableHead
Table.Cell = TableCell
Table.Body = TableBody

export default Table




