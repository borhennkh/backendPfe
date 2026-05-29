import { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/store'
import Sidebar from './components/Sidebar'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import KeycloakManagement from './pages/KeycloakManagement'
import StoryLibrary from './pages/StoryLibrary'
import MonitoringData from './pages/MonitoringData'
import ContainerHealth from './pages/ContainerHealth'

function AppContent() {
  const { token } = useAuthStore()

  if (!token) {
    return <Login />
  }

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <main className="flex-1 overflow-y-auto">
        <Routes>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/keycloak" element={<KeycloakManagement />} />
          <Route path="/stories" element={<StoryLibrary />} />
          <Route path="/monitoring" element={<MonitoringData />} />
          <Route path="/containers" element={<ContainerHealth />} />
          <Route path="/" element={<Navigate to="/dashboard" />} />
        </Routes>
      </main>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

export default App
