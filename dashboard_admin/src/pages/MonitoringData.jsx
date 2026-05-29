import { useEffect, useState } from 'react'
import { monitoringAPI } from '../services/adminAPI'
import { Trash2, Eye, RefreshCw, Smartphone, Clock, Shield, Activity, FileText } from 'lucide-react'

export default function MonitoringData() {
  const [activeTab, setActiveTab] = useState('devices')
  const [devices, setDevices] = useState([])
  const [appLimits, setAppLimits] = useState([])
  const [routines, setRoutines] = useState([])
  const [commandQueue, setCommandQueue] = useState([])
  const [activityLogs, setActivityLogs] = useState([])
  const [loading, setLoading] = useState(false)
  const [selectedItem, setSelectedItem] = useState(null)
  const [showDetailModal, setShowDetailModal] = useState(false)

  useEffect(() => {
    loadData()
  }, [activeTab])

  const loadData = async () => {
    try {
      setLoading(true)
      if (activeTab === 'devices') {
        const response = await monitoringAPI.listPairedDevices({ limit: 50 })
        setDevices(response.data)
      } else if (activeTab === 'limits') {
        const response = await monitoringAPI.listAppLimits({ limit: 50 })
        setAppLimits(response.data)
      } else if (activeTab === 'routines') {
        const response = await monitoringAPI.listRoutines({ limit: 50 })
        setRoutines(response.data)
      } else if (activeTab === 'commands') {
        const response = await monitoringAPI.listCommandQueue({ limit: 50 })
        setCommandQueue(response.data)
      } else if (activeTab === 'logs') {
        const response = await monitoringAPI.listActivityLogs({ limit: 50 })
        setActivityLogs(response.data)
      }
    } catch (err) {
      console.error('Failed to load data:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleUnpairDevice = async (deviceId) => {
    if (window.confirm('Are you sure you want to unpair this device?')) {
      try {
        await monitoringAPI.unpairDevice(deviceId)
        loadData()
      } catch (err) {
        console.error('Failed to unpair:', err)
      }
    }
  }

  const handleDeleteLimit = async (limitId) => {
    if (window.confirm('Are you sure?')) {
      try {
        await monitoringAPI.deleteAppLimit(limitId)
        loadData()
      } catch (err) {
        console.error('Failed to delete:', err)
      }
    }
  }

  const handleExecuteCommand = async (commandId) => {
    try {
      await monitoringAPI.executeCommand(commandId)
      alert('Command executed')
      loadData()
    } catch (err) {
      console.error('Failed to execute:', err)
    }
  }

  const handleCancelCommand = async (commandId) => {
    try {
      await monitoringAPI.cancelCommand(commandId)
      loadData()
    } catch (err) {
      console.error('Failed to cancel:', err)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900">Monitoring Data</h1>
            <p className="text-gray-600 mt-1">Device & Activity Monitoring</p>
          </div>
          <button
            onClick={loadData}
            disabled={loading}
            className="flex items-center space-x-2 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white px-6 py-3 rounded-xl shadow-lg transition-all duration-200 transform hover:scale-105"
          >
            <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            <span className="font-medium">Refresh</span>
          </button>
        </div>

        {/* Tabs */}
        <div className="bg-white rounded-xl shadow-lg p-2 mb-6 inline-flex space-x-2">
          {[
            { id: 'devices', label: 'Devices', icon: Smartphone },
            { id: 'limits', label: 'App Limits', icon: Shield },
            { id: 'routines', label: 'Routines', icon: Clock },
            { id: 'commands', label: 'Commands', icon: Activity },
            { id: 'logs', label: 'Logs', icon: FileText },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-3 rounded-lg font-medium transition-all duration-200 ${
                activeTab === tab.id
                  ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {/* Content */}
        <div className="bg-white rounded-xl shadow-lg overflow-hidden">
          {loading ? (
            <div className="flex justify-center p-12">
              <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-600 border-t-transparent"></div>
            </div>
          ) : (
            <>
              {/* Devices Tab */}
              {activeTab === 'devices' && (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50 border-b">
                      <tr>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-900">Device ID</th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-900">Device Name</th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-900">Parent</th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-900">Last Active</th>
                        <th className="px-6 py-4 text-left text-sm font-semibold text-gray-900">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {devices.map((device) => (
                        <tr key={device.id} className="hover:bg-blue-50 transition-colors">
                          <td className="px-6 py-4 text-sm font-medium text-gray-900">{device.id}</td>
                          <td className="px-6 py-4 text-sm text-gray-700">{device.name}</td>
                          <td className="px-6 py-4 text-sm text-gray-700">{device.parentEmail}</td>
                          <td className="px-6 py-4 text-sm text-gray-600">{new Date(device.lastActive).toLocaleString()}</td>
                          <td className="px-6 py-4 text-sm space-x-2 flex">
                            <button
                              onClick={() => {
                                setSelectedItem(device)
                                setShowDetailModal(true)
                              }}
                              className="p-2 text-blue-600 hover:bg-blue-100 rounded-lg transition-colors"
                            >
                              <Eye className="w-4 h-4" />
                            </button>
                            <button
                              onClick={() => handleUnpairDevice(device.id)}
                              className="p-2 text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* App Limits Tab */}
              {activeTab === 'limits' && (
                <div className="space-y-4 p-6">
                  {appLimits.map((limit) => (
                    <div key={limit.id} className="border border-gray-200 rounded-xl p-6 hover:bg-blue-50 transition-colors">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <p className="text-lg font-bold text-gray-900">{limit.appName}</p>
                          <div className="flex items-center space-x-4 mt-2">
                            <span className="text-sm text-gray-600 bg-gray-100 px-3 py-1 rounded">
                              Limit: {limit.limitMinutes} minutes/day
                            </span>
                            <span className="text-sm text-gray-600 bg-gray-100 px-3 py-1 rounded">
                              Device: {limit.deviceId}
                            </span>
                          </div>
                        </div>
                        <button
                          onClick={() => handleDeleteLimit(limit.id)}
                          className="p-2 text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                        >
                          <Trash2 className="w-5 h-5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Routines Tab */}
              {activeTab === 'routines' && (
                <div className="space-y-4 p-6">
                  {routines.map((routine) => (
                    <div key={routine.id} className="border border-gray-200 rounded-xl p-6 hover:bg-blue-50 transition-colors">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <p className="text-lg font-bold text-gray-900">{routine.name}</p>
                          <div className="flex items-center space-x-4 mt-2">
                            <span className="text-sm text-gray-600 bg-gray-100 px-3 py-1 rounded">
                              Type: {routine.type}
                            </span>
                            <span className="text-sm text-gray-600 bg-gray-100 px-3 py-1 rounded">
                              Schedule: {routine.schedule}
                            </span>
                          </div>
                        </div>
                        <button
                          onClick={() => {
                            setSelectedItem(routine)
                            setShowDetailModal(true)
                          }}
                          className="p-2 text-blue-600 hover:bg-blue-100 rounded-lg transition-colors"
                        >
                          <Eye className="w-5 h-5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Command Queue Tab */}
              {activeTab === 'commands' && (
                <div className="space-y-4 p-6">
                  {commandQueue.map((cmd) => (
                    <div key={cmd.id} className={`border rounded-xl p-6 ${
                      cmd.status === 'pending' 
                        ? 'bg-gradient-to-r from-yellow-50 to-orange-50 border-yellow-300' 
                        : 'border-gray-200 hover:bg-blue-50 transition-colors'
                    }`}>
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <p className="text-lg font-bold text-gray-900">{cmd.command}</p>
                          <div className="flex items-center space-x-4 mt-2">
                            <span className="text-sm text-gray-600 bg-gray-100 px-3 py-1 rounded">
                              Device: {cmd.deviceId}
                            </span>
                            <span className={`text-xs font-semibold px-3 py-1 rounded ${
                              cmd.status === 'pending' 
                                ? 'bg-yellow-200 text-yellow-800' 
                                : 'bg-gray-200 text-gray-800'
                            }`}>
                              {cmd.status}
                            </span>
                          </div>
                        </div>
                        <div className="flex space-x-2">
                          {cmd.status === 'pending' && (
                            <>
                              <button
                                onClick={() => handleExecuteCommand(cmd.id)}
                                className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors font-medium"
                              >
                                Execute
                              </button>
                              <button
                                onClick={() => handleCancelCommand(cmd.id)}
                                className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors font-medium"
                              >
                                Cancel
                              </button>
                            </>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Activity Logs Tab */}
              {activeTab === 'logs' && (
                <div className="space-y-4 p-6">
                  {activityLogs.map((log, idx) => (
                    <div key={idx} className="border border-gray-200 rounded-xl p-6 hover:bg-blue-50 transition-colors">
                      <div className="flex justify-between items-start">
                        <div className="flex-1">
                          <p className="text-lg font-bold text-gray-900">{log.action}</p>
                          <p className="text-sm text-gray-600 mt-2">{log.details}</p>
                          <p className="text-xs text-gray-500 mt-3 bg-gray-100 px-3 py-1 rounded inline-block">
                            {new Date(log.timestamp).toLocaleString()}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>

        {/* Detail Modal */}
        {showDetailModal && selectedItem && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full">
              <h2 className="text-2xl font-bold text-gray-900 mb-6">Details</h2>
              <pre className="bg-gray-50 p-4 rounded-xl text-sm overflow-auto max-h-64 border border-gray-200">
                {JSON.stringify(selectedItem, null, 2)}
              </pre>
              <button
                onClick={() => {
                  setShowDetailModal(false)
                  setSelectedItem(null)
                }}
                className="w-full mt-6 bg-gradient-to-r from-gray-600 to-gray-700 hover:from-gray-700 hover:to-gray-800 text-white py-3 rounded-xl font-medium transition-all duration-200"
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
