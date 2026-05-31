export const formatDate = (date) => {
  if (!date) return 'N/A'
  return new Date(date).toLocaleString()
}

export const formatBytes = (bytes) => {
  if (bytes === 0) return '0 Bytes'
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

export const truncateText = (text, length = 100) => {
  if (!text || text.length <= length) return text
  return text.substring(0, length) + '...'
}

export const getStatusColor = (status) => {
  const colors = {
    healthy: 'bg-green-100 text-green-800',
    running: 'bg-green-100 text-green-800',
    active: 'bg-green-100 text-green-800',
    completed: 'bg-green-100 text-green-800',
    warning: 'bg-yellow-100 text-yellow-800',
    pending: 'bg-yellow-100 text-yellow-800',
    paused: 'bg-yellow-100 text-yellow-800',
    error: 'bg-red-100 text-red-800',
    stopped: 'bg-red-100 text-red-800',
    failed: 'bg-red-100 text-red-800',
    disabled: 'bg-gray-100 text-gray-800',
    inactive: 'bg-gray-100 text-gray-800',
  }
  return colors[status] || 'bg-gray-100 text-gray-800'
}

export const generateId = () => {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
}

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
