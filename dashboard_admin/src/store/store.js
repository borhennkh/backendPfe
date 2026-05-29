import { create } from 'zustand'

export const useAuthStore = create((set) => ({
  token: localStorage.getItem('admin_token') || null,
  user: null,
  
  setToken: (token) => {
    localStorage.setItem('admin_token', token)
    set({ token })
  },
  
  setUser: (user) => set({ user }),
  
  logout: () => {
    localStorage.removeItem('admin_token')
    set({ token: null, user: null })
  }
}))

export const useKeycloakStore = create((set) => ({
  realms: [],
  users: [],
  roles: [],
  events: [],
  loading: false,
  error: null,
  
  setRealms: (realms) => set({ realms }),
  setUsers: (users) => set({ users }),
  setRoles: (roles) => set({ roles }),
  setEvents: (events) => set({ events }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error })
}))

export const useStoryStore = create((set) => ({
  stories: [],
  selectedStory: null,
  loading: false,
  error: null,
  
  setStories: (stories) => set({ stories }),
  setSelectedStory: (story) => set({ selectedStory: story }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error })
}))

export const useMonitoringStore = create((set) => ({
  pairedDevices: [],
  appLimits: [],
  routines: [],
  commandQueue: [],
  activityLogs: [],
  loading: false,
  error: null,
  
  setPairedDevices: (devices) => set({ pairedDevices: devices }),
  setAppLimits: (limits) => set({ appLimits: limits }),
  setRoutines: (routines) => set({ routines }),
  setCommandQueue: (queue) => set({ commandQueue: queue }),
  setActivityLogs: (logs) => set({ activityLogs: logs }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error })
}))

export const useContainerStore = create((set) => ({
  containers: [],
  loading: false,
  error: null,
  
  setContainers: (containers) => set({ containers }),
  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error })
}))
