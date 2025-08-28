import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'
import DisclaimerBanner from '../components/DisclaimerBanner'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'AI Policy Analyzer',
  description: 'Compare and analyze AI regulations across jurisdictions',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="min-h-screen bg-gray-50">
          <header className="bg-white shadow-sm border-b">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex justify-between items-center py-4">
                <h1 className="text-2xl font-bold text-gray-900">
                  AI Policy Analyzer
                </h1>
                <nav className="space-x-4">
                  <a href="/" className="text-gray-600 hover:text-gray-900">Home</a>
                  <a href="/comparisons" className="text-gray-600 hover:text-gray-900">Comparisons</a>
                  <a href="/qa" className="text-gray-600 hover:text-gray-900">Q&A</a>
                  <a href="/reports" className="text-gray-600 hover:text-gray-900">Reports</a>
                </nav>
              </div>
            </div>
          </header>

          {/* Disclaimer Banner */}
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
            <DisclaimerBanner />
          </div>

          <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
            {children}
          </main>

          {/* Footer with disclaimer */}
          <DisclaimerBanner variant="footer" />
        </div>
      </body>
    </html>
  )
}
