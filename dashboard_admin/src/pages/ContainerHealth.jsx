import { useEffect, useState } from 'react'
import { containerAPI } from '../services/adminAPI'
import { Play, Square, RotateCw, AlertCircle, CheckCircle, Server, RefreshCw, FileText } from 'lucide-react'

export default function ContainerHealth() {
  const [containers, setContainers] = useState([])
  const [loading, setLoading] = useState(false)
  const [selectedContainer, setSelectedContainer] = useState(null)
  const [logs, setLogs] = useState([])
  const [showLogsModal, setShowLogsModal] = useState(false)

  useEffect(() => {
    loadContainers()
    const interval = setInterval(loadContainers, 10000)
    return () => clearInterval(interval)
  }, [])

  const loadContainers = async () => {
    try {
      setLoading(true)
      const response = await containerAPI.listContainers()
      setContainers(response.data)
    } catch (err) {
      console.error('Failed to load containers:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleRestartContainer = async (containerName) => {
    if (window.confirm(`Restart ${containerName}?`)) {
      try {
        await containerAPI.restartContainer(containerName)
        alert('Container restart initiated')
        loadContainers()
      } catch (err) {
        console.error('Failed to restart:', err)
      }
    }
  }

  const handleStopContainer = async (containerName) => {
    if (window.confirm(`Stop ${containerName}?`)) {
      try {
        await containerAPI.stopContainer(containerName)
        alert('Container stop initiated')
        loadContainers()
      } catch (err) {
        console.error('Failed to stop:', err)
      }
    }
  }

  const handleStartContainer = async (containerName) => {
    try {
      await containerAPI.startContainer(containerName)
      alert('Container start initiated')
      loadContainers()
    } catch (err) {
      console.error('Failed to start:', err)
    }
  }

  const handleViewLogs = async (containerName) => {
    try {
      const response = await containerAPI.getContainerLogs(containerName, { tail: 100 })
      setLogs(response.data)
      setSelectedContainer(containerName)
      setShowLogsModal(true)
    } catch (err) {
      console.error('Failed to get logs:', err)
    }
  }

  const getStatusColor = (status) => {
    if (status === 'running') return 'bg-green-100 text-green-700 border border-green-200'
    if (status === 'paused') return 'bg-yellow-100 text-yellow-700 border border-yellow-200'
    if (status === 'stopped') return 'bg-red-100 text-red-700 border border-red-200'
    return 'bg-gray-100 text-gray-700 border border-gray-200'
  }

  const getHealthIcon = (health) => {
    if (health === 'healthy') return <CheckCircle className="w-6 h-6 text-green-600" />
    if (health === 'unhealthy') return <AlertCircle className="w-6 h-6 text-red-600" />
    return <AlertCircle className="w-6 h-6 text-yellow-600" />
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900">Container Health</h1>
            <p className="text-gray-600 mt-1">Docker Container Monitoring & Management</p>
          </div>
          <button
            onClick={loadContainers}
            disabled={loading}
            className="flex items-center space-x-2 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white px-6 py-3 rounded-xl shadow-lg transition-all duration-200 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
          >
            <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            <span className="font-medium">Refresh</span>
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {loading && containers.length === 0 ? (
            <div className="flex justify-center col-span-2 p-12">
              <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-600 border-t-transparent"></div>
            </div>
          ) : (
            containers.map((container) => (
              <div key={container.id} className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-blue-600 hover:shadow-xl transition-shadow">
                <div className="flex items-start justify-between mb-6">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3 mb-2">
                      <Server className="w-6 h-6 text-blue-600" />
                      <h3 className="text-xl font-bold text-gray-900">{container.name}</h3>
                    </div>
                    <p className="text-sm text-gray-600">{container.image}</p>
                  </div>
                  <div className="flex items-center space-x-3">
                    {getHealthIcon(container.health)}
                    <span className={`text-xs font-semibold px-4 py-2 rounded-full ${getStatusColor(container.status)}`}>
                      {container.status}
                    </span>
                  </div>
                </div>

                {/* Container Stats */}
                <div className="grid grid-cols-3 gap-4 mb-6 p-4 bg-gradient-to-br from-gray-50 to-gray-100 rounded-xl">
                  <div className="text-center">
                    <p className="text-xs text-gray-600 font-medium uppercase tracking-wide">CPU</p>
                    <p className="text-2xl font-bold text-gray-900 mt-1">{container.cpuUsage}%</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-gray-600 font-medium uppercase tracking-wide">Memory</p>
                    <p className="text-2xl font-bold text-gray-900 mt-1">{container.memoryUsage}MB</p>
                  </div>
                  <div className="text-center">
                    <p className="text-xs text-gray-600 font-medium uppercase tracking-wide">Uptime</p>
                    <p className="text-2xl font-bold text-gray-900 mt-1">{container.uptime}</p>
                  </div>
                </div>

                {/* Health Details */}
                {container.health !== 'healthy' && (
                  <div className="mb-6 p-4 bg-gradient-to-r from-yellow-50 to-orange-50 border border-yellow-200 rounded-xl">
                    <p className="text-sm text-yellow-800 font-medium">
                      <strong>Issue:</strong> {container.healthMessage}
                    </p>
                  </div>
                )}

                {/* Port Mappings */}
                {container.ports && container.ports.length > 0 && (
                  <div className="mb-6">
                    <p className="text-sm font-semibold text-gray-700 mb-3">Port Mappings:</p>
                    <div className="flex flex-wrap gap-2">
                      {container.ports.map((port, idx) => (
                        <span key={idx} className="text-xs bg-blue-100 text-blue-700 px-3 py-1 rounded-full font-medium">
                          {port.hostPort}:{port.containerPort}/{port.protocol}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Actions */}
                <div className="flex space-x-3 pt-4 border-t border-gray-200">
                  {container.status === 'running' ? (
                    <>
                      <button
                        onClick={() => handleRestartContainer(container.name)}
                        className="flex-1 flex items-center justify-center space-x-2 bg-gradient-to-r from-yellow-500 to-yellow-600 hover:from-yellow-600 hover:to-yellow-700 text-white py-3 px-4 rounded-xl font-medium transition-all duration-200"
                      >
                        <RotateCw className="w-4 h-4" />
                        <span>Restart</span>
                      </button>
                      <button
                        onClick={() => handleStopContainer(container.name)}
                        className="flex-1 flex items-center justify-center space-x-2 bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white py-3 px-4 rounded-xl font-medium transition-all duration-200"
                      >
                        <Square className="w-4 h-4" />
                        <span>Stop</span>
                      </button>
                    </>
                  ) : (
                    <button
                      onClick={() => handleStartContainer(container.name)}
                      className="flex-1 flex items-center justify-center space-x-2 bg-gradient-to-r from-green-500 to-green-600 hover:from-green-600 hover:to-green-700 text-white py-3 px-4 rounded-xl font-medium transition-all duration-200"
                    >
                      <Play className="w-4 h-4" />
                      <span>Run</span>
                    </button>
                  )}
                  <button
                    onClick={() => handleViewLogs(container.name)}
                    className="flex-1 flex items-center justify-center space-x-2 bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white py-3 px-4 rounded-xl font-medium transition-all duration-200"
                  >
                    <FileText className="w-4 h-4" />
                    <span>Logs</span>
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Logs Modal */}
        {showLogsModal && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-4xl w-full max-h-[80vh] overflow-hidden flex flex-col">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-gray-900 flex items-center space-x-3">
                  <FileText className="w-6 h-6 text-blue-600" />
                  <span>Logs - {selectedContainer}</span>
                </h2>
                <button
                  onClick={() => {
                    setShowLogsModal(false)
                    setSelectedContainer(null)
                    setLogs([])
                  }}
                  className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <Square className="w-5 h-5 text-gray-600" />
                </button>
              </div>
              <div className="flex-1 overflow-y-auto bg-gray-900 text-green-400 p-6 rounded-xl font-mono text-sm mb-6 border border-gray-700">
                {Array.isArray(logs) ? (
                  logs.map((line, idx) => (
                    <div key={idx} className="mb-1">{line}</div>
                  ))
                ) : (
                  <div>{logs}</div>
                )}
              </div>
              <button
                onClick={() => {
                  setShowLogsModal(false)
                  setSelectedContainer(null)
                  setLogs([])
                }}
                className="w-full bg-gradient-to-r from-gray-600 to-gray-700 hover:from-gray-700 hover:to-gray-800 text-white py-3 rounded-xl font-medium transition-all duration-200"
              >
                Close
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
