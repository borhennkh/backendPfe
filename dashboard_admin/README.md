# Admin Dashboard for Kids App

A comprehensive React-based admin dashboard for managing all aspects of the Kids App platform.

## Features

### 🔐 Keycloak Management
- Create and manage parent accounts
- Enable/disable user accounts
- Reset passwords with temporary flag
- Manage user roles and permissions
- Inspect authentication events and login history

### 📖 Story Library Curation
- Browse AI-generated story library
- View and review flagged stories (safety layer catches)
- Approve or reject flagged content
- Delete inappropriate stories
- Monitor content metrics and statistics

### 📊 Monitoring & Control
- Inspect paired devices and active sessions
- Manage app usage limits per child/device
- Configure routines (bedtime, homework time, etc.)
- Review and execute pending commands
- Export activity logs for analysis

### 🐳 Container Health
- Monitor health of all running services
- View real-time resource usage (CPU, memory)
- Restart, stop, or start containers
- Stream container logs for debugging
- System-wide health dashboard

## Quick Start

### Prerequisites
- Node.js 18+
- Backend core-service running on port 3000
- Keycloak running on port 8080
- Optional: Docker for containerized deployment

### Installation

```bash
# Install dependencies
npm install

# Create environment file
cp .env.example .env

# Start development server
npm run dev
```

Visit `http://localhost:5173` in your browser.

### Default Credentials
- Email: `admin@example.com`
- Password: `admin` (change in production!)

### Environment Configuration

Create a `.env` file in the project root:

```env
VITE_API_URL=http://localhost:3000
VITE_KEYCLOAK_URL=http://localhost:8080
```

**Important:** Vite uses `import.meta.env.VITE_*` convention. All environment variables must be prefixed with `VITE_`.

## Project Structure

```
dashboard_admin/
├── src/
│   ├── components/          # Reusable UI components
│   │   └── Sidebar.jsx      # Navigation sidebar
│   ├── pages/               # Page components
│   │   ├── Dashboard.jsx    # Overview dashboard
│   │   ├── Login.jsx        # Admin login
│   │   ├── KeycloakManagement.jsx
│   │   ├── StoryLibrary.jsx
│   │   ├── MonitoringData.jsx
│   │   └── ContainerHealth.jsx
│   ├── services/            # API services
│   │   ├── api.js           # Axios instance
│   │   └── adminAPI.js      # Admin API endpoints
│   ├── store/               # State management (Zustand)
│   │   └── store.js
│   ├── App.jsx              # Main app component
│   ├── main.jsx             # Entry point
│   └── index.css            # Global styles
├── index.html               # HTML template
├── package.json
├── vite.config.js           # Vite configuration
├── tailwind.config.js       # Tailwind CSS config
├── postcss.config.js        # PostCSS config
└── SETUP.md                 # Setup instructions
```

## API Integration

The dashboard communicates with the backend via RESTful APIs:

### Authentication
- `POST /admin/auth/login` - Admin login

### Keycloak Endpoints
- `GET /admin/keycloak/users` - List users
- `POST /admin/keycloak/users` - Create user
- `PUT /admin/keycloak/users/:userId/disable` - Disable user
- `POST /admin/keycloak/users/:userId/reset-password` - Reset password
- `GET /admin/keycloak/roles` - List roles
- `GET /admin/keycloak/events` - Auth events

### Story Management
- `GET /admin/stories` - List stories
- `GET /admin/stories/flagged` - Flagged stories
- `POST /admin/stories/:storyId/approve-flag` - Approve story
- `POST /admin/stories/:storyId/reject-flag` - Reject story
- `DELETE /admin/stories/:storyId` - Delete story

### Monitoring
- `GET /admin/monitoring/devices` - List devices
- `GET /admin/monitoring/app-limits` - App limits
- `GET /admin/monitoring/routines` - Routines
- `GET /admin/monitoring/activity-logs` - Activity logs

### Containers
- `GET /admin/containers` - List containers
- `POST /admin/containers/:name/restart` - Restart container
- `GET /admin/containers/:name/logs` - Container logs

## Technology Stack

- **Frontend**: React 18, Vite
- **Styling**: Tailwind CSS
- **State Management**: Zustand
- **HTTP Client**: Axios
- **Icons**: Lucide React
- **Routing**: React Router DOM
- **Date Handling**: date-fns

## Development

### Available Scripts

```bash
# Start dev server (http://localhost:5173)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Code Style

- Functional components with hooks
- Zustand for state management
- Tailwind CSS for styling
- Standard JavaScript modules

## Security Considerations

⚠️ **Important**: The current implementation includes:
- [ ] Admin authentication via JWT tokens (24-hour expiry)
- [ ] AdminGuard for route protection (commented out - activate in production)
- [ ] CORS configuration required

**Production Checklist:**
- [ ] Enable AdminGuard on all protected endpoints
- [ ] Implement request validation DTOs
- [ ] Add audit logging for sensitive operations
- [ ] Use secure password policies
- [ ] Enable HTTPS/SSL
- [ ] Implement rate limiting
- [ ] Add comprehensive error handling
- [ ] Set up monitoring and alerting

## Backend Integration

For backend setup and API implementation details, see:
- [ADMIN_DASHBOARD_GUIDE.md](../ADMIN_DASHBOARD_GUIDE.md) - Backend integration guide
- [SETUP.md](./SETUP.md) - Complete setup instructions

## Troubleshooting

### Dashboard Won't Load
1. Check backend is running: `curl http://localhost:3000/health`
2. Check frontend dev server: `http://localhost:5173`
3. Check browser console for errors

### API Connection Errors
1. Verify `REACT_APP_API_URL` in `.env`
2. Check backend CORS settings
3. Ensure backend is running and accessible

### Keycloak Integration Issues
1. Verify Keycloak is running on port 8080
2. Check admin credentials in backend `.env`
3. Verify realm name matches configuration

## Contributing

When adding new admin features:

1. Create new page component in `src/pages/`
2. Add API methods in `src/services/adminAPI.js`
3. Add Zustand store state in `src/store/store.js`
4. Create corresponding backend controller/service
5. Add navigation link in `src/components/Sidebar.jsx`

## License

Part of the Kids App project - All rights reserved

## Support

For issues, questions, or feature requests:
1. Check existing documentation
2. Review backend API logs
3. Check browser console for errors
4. Refer to project README and setup guides
