import { useEffect, useState } from 'react'
import { containerAPI, keycloakAPI, storyAPI, monitoringAPI } from '../services/adminAPI'
import { RefreshCw, Users, BookOpen, Smartphone, Server, Activity, TrendingUp, AlertTriangle } from 'lucide-react'

export default function Dashboard() {
  const [stats, setStats] = useState({
    containers: null,
    users: null,
    stories: null,
    devices: null,
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetchAllStats()
  }, [])

  const fetchAllStats = async () => {
    try {
      setLoading(true)
      setError(null)

      const [containers, users, stories, devices] = await Promise.allSettled([
        containerAPI.getSystemHealth(),
        keycloakAPI.listUsers({ max: 1 }),
        storyAPI.getContentMetrics(),
        monitoringAPI.listPairedDevices(1),
      ])

      setStats({
        containers: containers.status === 'fulfilled' ? containers.data : null,
        users: users.status === 'fulfilled' ? { count: users.data?.length || 0 } : null,
        stories: stories.status === 'fulfilled' ? stories.data : null,
        devices: devices.status === 'fulfilled' ? { count: devices.data?.length || 0 } : null,
      })
    } catch (err) {
      setError('Failed to load dashboard stats')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const StatCard = ({ title, value, subtitle, icon, color, trend }) => (
    <div className={`bg-white rounded-xl shadow-lg p-6 border-l-4 ${color}`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-gray-600 text-sm font-medium uppercase tracking-wide">{title}</p>
          <p className="text-4xl font-bold text-gray-900 mt-2">{value}</p>
          {subtitle && <p className="text-sm text-gray-500 mt-1">{subtitle}</p>}
          {trend && (
            <div className="flex items-center mt-2 text-sm">
              <TrendingUp className={`w-4 h-4 mr-1 ${trend > 0 ? 'text-green-600' : 'text-red-600'}`} />
              <span className={trend > 0 ? 'text-green-600' : 'text-red-600'}>
                {trend > 0 ? '+' : ''}{trend}%
              </span>
              <span className="text-gray-500 ml-2">vs last week</span>
            </div>
          )}
        </div>
        <div className={`p-3 rounded-lg ${color.replace('border-', 'bg-').replace('-600', '-100')}`}>
          {icon}
        </div>
      </div>
    </div>
  )

  const MetricBar = ({ label, value, max, color }) => (
    <div className="mb-3">
      <div className="flex justify-between text-sm mb-1">
        <span className="text-gray-700 font-medium">{label}</span>
        <span className="text-gray-600">{value}/{max}</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className={`h-2 rounded-full ${color}`}
          style={{ width: `${(value / max) * 100}%` }}
        />
      </div>
    </div>
  )

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900">Admin Dashboard</h1>
            <p className="text-gray-600 mt-1">Kids App Management Overview</p>
          </div>
          <button
            onClick={fetchAllStats}
            disabled={loading}
            className="flex items-center space-x-2 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white px-6 py-3 rounded-xl shadow-lg transition-all duration-200 transform hover:scale-105"
          >
            <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            <span className="font-medium">Refresh</span>
          </button>
        </div>

        {error && (
          <div className="bg-red-50 border-l-4 border-red-500 text-red-700 px-6 py-4 rounded-xl mb-6 flex items-center shadow-sm">
            <AlertTriangle className="w-6 h-6 mr-3" />
            <div>
              <p className="font-medium">Error Loading Dashboard</p>
              <p className="text-sm">{error}</p>
            </div>
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center h-96">
            <div className="text-center">
              <div className="animate-spin rounded-full h-16 w-16 border-4 border-blue-600 border-t-transparent mx-auto mb-4"></div>
              <p className="text-gray-600">Loading dashboard data...</p>
            </div>
          </div>
        ) : (
          <div className="space-y-8">
            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <StatCard
                title="Total Users"
                value={stats.users?.count || 0}
                subtitle="Registered in Keycloak"
                icon={<Users className="w-6 h-6 text-blue-600" />}
                color="border-blue-600"
                trend={12}
              />
              <StatCard
                title="Stories"
                value={stats.stories?.totalStories || 0}
                subtitle={`${stats.stories?.flaggedCount || 0} flagged`}
                icon={<BookOpen className="w-6 h-6 text-green-600" />}
                color="border-green-600"
                trend={8}
              />
              <StatCard
                title="Paired Devices"
                value={stats.devices?.count || 0}
                subtitle="Active connections"
                icon={<Smartphone className="w-6 h-6 text-purple-600" />}
                color="border-purple-600"
                trend={5}
              />
              <StatCard
                title="Containers"
                value={stats.containers?.runningContainers || 0}
                subtitle={`${stats.containers?.totalContainers || 0} total`}
                icon={<Server className="w-6 h-6 text-orange-600" />}
                color="border-orange-600"
                trend={0}
              />
            </div>

            {/* System Health & Activity */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-xl shadow-lg p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-gray-900 flex items-center">
                    <Activity className="w-5 h-5 mr-2 text-blue-600" />
                    System Health
                  </h2>
                  <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-medium">
                    {stats.containers?.systemHealth || 0}% Healthy
                  </span>
                </div>
                <div className="space-y-4">
                  <MetricBar
                    label="CPU Usage"
                    value={stats.containers?.totalCpuUsage || 0}
                    max={100}
                    color="bg-blue-600"
                  />
                  <MetricBar
                    label="Memory Usage"
                    value={Math.min(stats.containers?.totalMemoryUsage || 0, 4096)}
                    max={4096}
                    color="bg-green-600"
                  />
                  <MetricBar
                    label="Container Health"
                    value={stats.containers?.runningContainers || 0}
                    max={stats.containers?.totalContainers || 1}
                    color="bg-purple-600"
                  />
                </div>
              </div>

              <div className="bg-white rounded-xl shadow-lg p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-6 flex items-center">
                  <BookOpen className="w-5 h-5 mr-2 text-green-600" />
                  Story Metrics
                </h2>
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg p-4">
                    <p className="text-sm text-gray-600 font-medium">Total Stories</p>
                    <p className="text-3xl font-bold text-blue-700 mt-1">{stats.stories?.totalStories || 0}</p>
                  </div>
                  <div className="bg-gradient-to-br from-green-50 to-green-100 rounded-lg p-4">
                    <p className="text-sm text-gray-600 font-medium">Approved</p>
                    <p className="text-3xl font-bold text-green-700 mt-1">{stats.stories?.approvedCount || 0}</p>
                  </div>
                  <div className="bg-gradient-to-br from-yellow-50 to-yellow-100 rounded-lg p-4">
                    <p className="text-sm text-gray-600 font-medium">Flagged</p>
                    <p className="text-3xl font-bold text-yellow-700 mt-1">{stats.stories?.flaggedCount || 0}</p>
                  </div>
                  <div className="bg-gradient-to-br from-red-50 to-red-100 rounded-lg p-4">
                    <p className="text-sm text-gray-600 font-medium">Rejected</p>
                    <p className="text-3xl font-bold text-red-700 mt-1">{stats.stories?.rejectedCount || 0}</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="bg-white rounded-xl shadow-lg p-6">
              <h2 className="text-xl font-bold text-gray-900 mb-6">Quick Actions</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <button className="flex items-center space-x-3 p-4 bg-gradient-to-r from-blue-50 to-blue-100 hover:from-blue-100 hover:to-blue-200 rounded-xl transition-all duration-200 group">
                  <Users className="w-6 h-6 text-blue-600 group-hover:scale-110 transition-transform" />
                  <span className="font-medium text-blue-700">Manage Users</span>
                </button>
                <button className="flex items-center space-x-3 p-4 bg-gradient-to-r from-green-50 to-green-100 hover:from-green-100 hover:to-green-200 rounded-xl transition-all duration-200 group">
                  <BookOpen className="w-6 h-6 text-green-600 group-hover:scale-110 transition-transform" />
                  <span className="font-medium text-green-700">Review Stories</span>
                </button>
                <button className="flex items-center space-x-3 p-4 bg-gradient-to-r from-purple-50 to-purple-100 hover:from-purple-100 hover:to-purple-200 rounded-xl transition-all duration-200 group">
                  <Smartphone className="w-6 h-6 text-purple-600 group-hover:scale-110 transition-transform" />
                  <span className="font-medium text-purple-700">Device Limits</span>
                </button>
                <button className="flex items-center space-x-3 p-4 bg-gradient-to-r from-orange-50 to-orange-100 hover:from-orange-100 hover:to-orange-200 rounded-xl transition-all duration-200 group">
                  <Server className="w-6 h-6 text-orange-600 group-hover:scale-110 transition-transform" />
                  <span className="font-medium text-orange-700">Containers</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
