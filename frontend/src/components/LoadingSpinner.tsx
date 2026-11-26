import React from 'react'
import { Loader2 } from 'lucide-react'

export const LoadingSpinner: React.FC<{ message?: string; size?: 'sm' | 'md' | 'lg' }> = ({
  message = 'Loading...',
  size = 'md',
}) => {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-7 h-7',
    lg: 'w-10 h-10',
  }

  return (
    <div className="flex flex-col items-center justify-center p-6 text-gray-500" role="status">
      <Loader2 className={`animate-spin text-sky-600 ${sizeClasses[size]}`} />
      {message && <p className="mt-2 text-sm text-gray-600">{message}</p>}
    </div>
  )
}
