import { useEffect, useState } from 'react'
import { storyAPI } from '../services/adminAPI'
import { AlertCircle, CheckCircle, Trash2, Eye, RefreshCw, BookOpen, TrendingUp } from 'lucide-react'

export default function StoryLibrary() {
  const [stories, setStories] = useState([])
  const [flaggedStories, setFlaggedStories] = useState([])
  const [activeTab, setActiveTab] = useState('all')
  const [loading, setLoading] = useState(false)
  const [selectedStory, setSelectedStory] = useState(null)
  const [showStoryModal, setShowStoryModal] = useState(false)
  const [metrics, setMetrics] = useState(null)

  useEffect(() => {
    loadStories()
    loadMetrics()
  }, [activeTab])

  const loadStories = async () => {
    try {
      setLoading(true)
      if (activeTab === 'all') {
        const response = await storyAPI.listStories({ limit: 50 })
        setStories(response.data)
      } else if (activeTab === 'flagged') {
        const response = await storyAPI.listFlaggedStories({ limit: 50 })
        setFlaggedStories(response.data)
      }
    } catch (err) {
      console.error('Failed to load stories:', err)
    } finally {
      setLoading(false)
    }
  }

  const loadMetrics = async () => {
    try {
      const response = await storyAPI.getContentMetrics()
      setMetrics(response.data)
    } catch (err) {
      console.error('Failed to load metrics:', err)
    }
  }

  const handleApproveFlaggedStory = async (storyId) => {
    try {
      await storyAPI.approveFlaggedStory(storyId)
      loadStories()
      loadMetrics()
    } catch (err) {
      console.error('Failed to approve:', err)
    }
  }

  const handleRejectFlaggedStory = async (storyId, reason) => {
    try {
      await storyAPI.rejectFlaggedStory(storyId, reason)
      loadStories()
      loadMetrics()
    } catch (err) {
      console.error('Failed to reject:', err)
    }
  }

  const handleDeleteStory = async (storyId) => {
    if (window.confirm('Are you sure you want to delete this story?')) {
      try {
        await storyAPI.deleteStory(storyId)
        loadStories()
        loadMetrics()
      } catch (err) {
        console.error('Failed to delete:', err)
      }
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 p-8">
      <div className="max-w-7xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-4xl font-bold text-gray-900">Story Library</h1>
            <p className="text-gray-600 mt-1">Content Management & Moderation</p>
          </div>
          <button
            onClick={() => {
              loadStories()
              loadMetrics()
            }}
            disabled={loading}
            className="flex items-center space-x-2 bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 text-white px-6 py-3 rounded-xl shadow-lg transition-all duration-200 transform hover:scale-105"
          >
            <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            <span className="font-medium">Refresh</span>
          </button>
        </div>

        {/* Metrics */}
        {metrics && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-blue-600">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium uppercase tracking-wide">Total Stories</p>
                  <p className="text-3xl font-bold text-gray-900 mt-2">{metrics.totalStories}</p>
                </div>
                <div className="p-3 bg-blue-100 rounded-lg">
                  <BookOpen className="w-6 h-6 text-blue-600" />
                </div>
              </div>
            </div>
            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-yellow-600">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium uppercase tracking-wide">Flagged</p>
                  <p className="text-3xl font-bold text-yellow-600 mt-2">{metrics.flaggedCount}</p>
                </div>
                <div className="p-3 bg-yellow-100 rounded-lg">
                  <AlertCircle className="w-6 h-6 text-yellow-600" />
                </div>
              </div>
            </div>
            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-green-600">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium uppercase tracking-wide">Approved</p>
                  <p className="text-3xl font-bold text-green-600 mt-2">{metrics.approvedCount}</p>
                </div>
                <div className="p-3 bg-green-100 rounded-lg">
                  <CheckCircle className="w-6 h-6 text-green-600" />
                </div>
              </div>
            </div>
            <div className="bg-white rounded-xl shadow-lg p-6 border-l-4 border-red-600">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium uppercase tracking-wide">Rejected</p>
                  <p className="text-3xl font-bold text-red-600 mt-2">{metrics.rejectedCount}</p>
                </div>
                <div className="p-3 bg-red-100 rounded-lg">
                  <TrendingUp className="w-6 h-6 text-red-600" />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="bg-white rounded-xl shadow-lg p-2 mb-6 inline-flex space-x-2">
          {[
            { id: 'all', label: 'All Stories' },
            { id: 'flagged', label: 'Flagged Stories' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-6 py-3 rounded-lg font-medium transition-all duration-200 ${
                activeTab === tab.id
                  ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-md'
                  : 'text-gray-600 hover:bg-gray-100'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Stories List */}
        <div className="bg-white rounded-xl shadow-lg overflow-hidden">
          {loading ? (
            <div className="flex justify-center p-12">
              <div className="animate-spin rounded-full h-12 w-12 border-4 border-blue-600 border-t-transparent"></div>
            </div>
          ) : activeTab === 'all' ? (
            <div className="space-y-4 p-6">
              {stories.map((story) => (
                <div key={story.id} className="border border-gray-200 rounded-xl p-6 hover:bg-blue-50 transition-colors">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className="text-lg font-bold text-gray-900">{story.title}</h3>
                      <p className="text-sm text-gray-600 mt-2">{story.description}</p>
                      <div className="flex items-center space-x-4 mt-3">
                        <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">By {story.author}</span>
                        <span className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">
                          {new Date(story.createdAt).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                    <div className="flex space-x-2 ml-4">
                      <button
                        onClick={() => {
                          setSelectedStory(story)
                          setShowStoryModal(true)
                        }}
                        className="p-2 text-blue-600 hover:bg-blue-100 rounded-lg transition-colors"
                        title="View"
                      >
                        <Eye className="w-5 h-5" />
                      </button>
                      <button
                        onClick={() => handleDeleteStory(story.id)}
                        className="p-2 text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                        title="Delete"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-4 p-6">
              {flaggedStories.map((story) => (
                <div key={story.id} className="border-2 border-yellow-300 rounded-xl p-6 bg-gradient-to-r from-yellow-50 to-orange-50">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center space-x-2 mb-3">
                        <AlertCircle className="w-6 h-6 text-yellow-600" />
                        <h3 className="text-lg font-bold text-gray-900">{story.title}</h3>
                      </div>
                      <p className="text-sm text-gray-700">{story.description}</p>
                      <div className="mt-3 bg-white rounded-lg p-3 border border-yellow-200">
                        <p className="text-sm text-yellow-800 font-medium">
                          <strong>Reason:</strong> {story.flagReason}
                        </p>
                      </div>
                    </div>
                    <div className="flex space-x-2 ml-4">
                      <button
                        onClick={() => handleApproveFlaggedStory(story.id)}
                        className="p-3 bg-green-100 hover:bg-green-200 text-green-700 rounded-lg transition-colors"
                        title="Approve"
                      >
                        <CheckCircle className="w-5 h-5" />
                      </button>
                      <button
                        onClick={() => handleRejectFlaggedStory(story.id, 'Inappropriate content')}
                        className="p-3 bg-red-100 hover:bg-red-200 text-red-700 rounded-lg transition-colors"
                        title="Reject"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Story Detail Modal */}
        {showStoryModal && selectedStory && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-2xl w-full max-h-[80vh] overflow-y-auto">
              <h2 className="text-2xl font-bold text-gray-900 mb-6">{selectedStory.title}</h2>
              <div className="prose prose-sm max-w-none mb-6 text-gray-700">
                <p>{selectedStory.content}</p>
              </div>
              <button
                onClick={() => {
                  setShowStoryModal(false)
                  setSelectedStory(null)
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
