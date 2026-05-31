import { useState } from 'react'
import { useAuthStore } from '../store/store'
import { LogOut, Key, Users, BookOpen, Activity, Container } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

export default function Sidebar() {
  const { logout, user } = useAuthStore()
  const navigate = useNavigate()
  const [isOpen, setIsOpen] = useState(true)

  const menuItems = [
    { label: 'Dashboard', path: '/dashboard', icon: 'Dashboard' },
    { label: 'Keycloak', path: '/keycloak', icon: 'Key' },
    { label: 'Story Library', path: '/stories', icon: 'BookOpen' },
    { label: 'Monitoring', path: '/monitoring', icon: 'Activity' },
    { label: 'Containers', path: '/containers', icon: 'Container' }
  ]

  const iconMap = {
    Dashboard: null,
    Key: <Key className="w-5 h-5" />,
    Users: <Users className="w-5 h-5" />,
    BookOpen: <BookOpen className="w-5 h-5" />,
    Activity: <Activity className="w-5 h-5" />,
    Container: <Container className="w-5 h-5" />
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <aside className={`${isOpen ? 'w-64' : 'w-20'} bg-gray-900 text-white transition-all duration-300 flex flex-col`}>
      <div className="p-4 border-b border-gray-700">
        <h1 className={`font-bold text-xl ${!isOpen && 'text-center'}`}>
          {isOpen ? 'Admin' : 'A'}
        </h1>
      </div>

      <nav className="flex-1 p-4">
        <ul className="space-y-2">
          {menuItems.map((item) => (
            <li key={item.path}>
              <button
                onClick={() => navigate(item.path)}
                className="w-full flex items-center space-x-3 px-4 py-2 rounded-lg hover:bg-gray-800 transition-colors"
              >
                {iconMap[item.icon]}
                {isOpen && <span>{item.label}</span>}
              </button>
            </li>
          ))}
        </ul>
      </nav>

      <div className="p-4 border-t border-gray-700">
        <button
          onClick={() => setIsOpen(!isOpen)}
          className="w-full px-4 py-2 text-sm bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors mb-2"
        >
          {isOpen ? 'Collapse' : 'Expand'}
        </button>
        <button
          onClick={handleLogout}
          className="w-full flex items-center space-x-2 px-4 py-2 bg-red-600 hover:bg-red-700 rounded-lg transition-colors"
        >
          <LogOut className="w-4 h-4" />
          {isOpen && <span>Logout</span>}
        </button>
      </div>
    </aside>
  )
}
