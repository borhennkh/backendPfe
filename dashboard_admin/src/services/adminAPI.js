import api from './api'

// Keycloak Admin APIs
export const keycloakAPI = {
  // User Management
  listUsers: () => api.get('/admin/keycloak/users'),
  createUser: (userData) => api.post('/admin/keycloak/users', userData),
  getUser: (userId) => api.get(`/admin/keycloak/users/${userId}`),
  updateUser: (userId, userData) => api.put(`/admin/keycloak/users/${userId}`, userData),
  disableUser: (userId) => api.put(`/admin/keycloak/users/${userId}/disable`),
  enableUser: (userId) => api.put(`/admin/keycloak/users/${userId}/enable`),
  deleteUser: (userId) => api.delete(`/admin/keycloak/users/${userId}`),
  
  // Password Management
  resetPassword: (userId, newPassword) => 
    api.post(`/admin/keycloak/users/${userId}/reset-password`, { newPassword }),
  setPasswordTemporary: (userId) => 
    api.post(`/admin/keycloak/users/${userId}/set-password-temporary`),
  
  // Roles Management
  listRoles: () => api.get('/admin/keycloak/roles'),
  createRole: (roleData) => api.post('/admin/keycloak/roles', roleData),
  deleteRole: (roleId) => api.delete(`/admin/keycloak/roles/${roleId}`),
  assignRoleToUser: (userId, roleId) => 
    api.post(`/admin/keycloak/users/${userId}/roles/${roleId}`),
  removeRoleFromUser: (userId, roleId) => 
    api.delete(`/admin/keycloak/users/${userId}/roles/${roleId}`),
  
  // Authentication Events
  listAuthEvents: (params) => api.get('/admin/keycloak/events', { params }),
  getEventDetails: (eventId) => api.get(`/admin/keycloak/events/${eventId}`),
  
  // Realm Management
  getRealm: () => api.get('/admin/keycloak/realm'),
  updateRealm: (realmData) => api.put('/admin/keycloak/realm', realmData)
}

// Story Library APIs
export const storyAPI = {
  listStories: (params) => api.get('/admin/stories', { params }),
  getStory: (storyId) => api.get(`/admin/stories/${storyId}`),
  updateStory: (storyId, storyData) => api.put(`/admin/stories/${storyId}`, storyData),
  deleteStory: (storyId) => api.delete(`/admin/stories/${storyId}`),
  flagStory: (storyId, reason) => api.post(`/admin/stories/${storyId}/flag`, { reason }),
  approveFlaggedStory: (storyId) => api.post(`/admin/stories/${storyId}/approve-flag`),
  rejectFlaggedStory: (storyId, reason) => api.post(`/admin/stories/${storyId}/reject-flag`, { reason }),
  listFlaggedStories: (params) => api.get('/admin/stories/flagged', { params }),
  getContentMetrics: () => api.get('/admin/stories/metrics')
}

// Monitoring Data APIs
export const monitoringAPI = {
  // Paired Devices
  listPairedDevices: (params) => api.get('/admin/monitoring/devices', { params }),
  getDeviceDetails: (deviceId) => api.get(`/admin/monitoring/devices/${deviceId}`),
  unpairDevice: (deviceId) => api.post(`/admin/monitoring/devices/${deviceId}/unpair`),
  
  // App Limits
  listAppLimits: (params) => api.get('/admin/monitoring/app-limits', { params }),
  updateAppLimit: (limitId, limitData) => api.put(`/admin/monitoring/app-limits/${limitId}`, limitData),
  deleteAppLimit: (limitId) => api.delete(`/admin/monitoring/app-limits/${limitId}`),
  
  // Routines
  listRoutines: (params) => api.get('/admin/monitoring/routines', { params }),
  getRoutine: (routineId) => api.get(`/admin/monitoring/routines/${routineId}`),
  updateRoutine: (routineId, routineData) => api.put(`/admin/monitoring/routines/${routineId}`, routineData),
  deleteRoutine: (routineId) => api.delete(`/admin/monitoring/routines/${routineId}`),
  
  // Command Queue
  listCommandQueue: (params) => api.get('/admin/monitoring/command-queue', { params }),
  executeCommand: (commandId) => api.post(`/admin/monitoring/command-queue/${commandId}/execute`),
  cancelCommand: (commandId) => api.post(`/admin/monitoring/command-queue/${commandId}/cancel`),
  
  // Activity Logs
  listActivityLogs: (params) => api.get('/admin/monitoring/activity-logs', { params }),
  exportActivityLogs: (params) => api.get('/admin/monitoring/activity-logs/export', { 
    params,
    responseType: 'blob'
  })
}

// Container Health APIs
export const containerAPI = {
  listContainers: () => api.get('/admin/containers'),
  getContainerHealth: (containerName) => api.get(`/admin/containers/${containerName}/health`),
  restartContainer: (containerName) => api.post(`/admin/containers/${containerName}/restart`),
  stopContainer: (containerName) => api.post(`/admin/containers/${containerName}/stop`),
  startContainer: (containerName) => api.post(`/admin/containers/${containerName}/start`),
  getContainerLogs: (containerName, params) => api.get(`/admin/containers/${containerName}/logs`, { params }),
  getSystemHealth: () => api.get('/admin/containers/system/health')
}
