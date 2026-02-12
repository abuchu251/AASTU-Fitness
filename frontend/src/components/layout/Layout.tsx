import { ReactNode } from 'react'
import Header from './Header'
import Sidebar from './Sidebar'

interface LayoutProps {
  children: ReactNode
}

const Layout = ({ children }: LayoutProps) => {
  return (
    <div className="min-h-screen bg-background flex">
      <Sidebar />
      <div className="flex-1 ml-sidebar">
        <Header />
        <main className="container mx-auto px-6 py-8" style={{ maxWidth: '1440px' }}>
          {children}
        </main>
      </div>
    </div>
  )
}

export default Layout




