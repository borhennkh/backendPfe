# Admin Dashboard - Setup Instructions

## Frontend Setup

### 1. Install dependencies
```bash
cd dashboard_admin
npm install
```

### 2. Environment configuration
Create a `.env` file in the `dashboard_admin` directory:
```env
VITE_API_URL=http://localhost:3000
VITE_KEYCLOAK_URL=http://localhost:8080
```

**Note:** Vite requires environment variables to be prefixed with `VITE_` and accessed via `import.meta.env`

### 3. Start development server
```bash
npm run dev
```

The dashboard will be available at `http://localhost:5173`

### 4. Build for production
```bash
npm run build
```

## Backend Setup

### 1. Install dependencies
```bash
cd core-service
npm install
```

### 2. Update .env file
Add these variables to your `.env` file:
```env
# Admin Authentication
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=secure-password-here
ADMIN_JWT_SECRET=your-jwt-secret-key-generate-with-openssl-rand-base64-32

# Keycloak Configuration
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=kids-app
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=admin
KEYCLOAK_CLIENT_ID=admin-cli
KEYCLOAK_CLIENT_SECRET=

# Service URLs
STORYTELLER_API_URL=http://localhost:3001
MONITORING_API_URL=http://localhost:8001

# Docker Configuration (for container management)
DOCKER_SOCKET=/var/run/docker.sock
```

### 3. Register AdminModule in app.module.ts
```typescript
import { AdminModule } from './modules/admin/admin.module'

@Module({
  imports: [
    // ... existing imports
    AdminModule,
  ],
})
export class AppModule {}
```

### 4. Install additional packages (if not already installed)
```bash
npm install --save-dev @nestjs/axios
npm install --save-dev axios
```

### 5. Start backend server
```bash
npm run start:dev
```

## Docker Compose Configuration

Add the admin dashboard to your docker-compose.yml:

```yaml
dashboard-admin:
  build:
    context: ./dashboard_admin
    dockerfile: Dockerfile.prod
  container_name: dashboard-admin
  restart: unless-stopped
  environment:
    REACT_APP_API_URL: http://localhost:3000
  ports:
    - "5173:3000"
  depends_on:
    - core-service
```

Create a `Dockerfile.prod` in dashboard_admin:

```dockerfile
# Build stage
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

# Production stage
FROM node:18-alpine

WORKDIR /app
RUN npm install -g serve

COPY --from=builder /app/dist ./dist

EXPOSE 3000
CMD ["serve", "-s", "dist", "-l", "3000"]
```

## Features Overview

### 🔐 Keycloak Management
- **User Management**: Create, disable, enable, and delete parent accounts
- **Password Reset**: Reset passwords with temporary flag
- **Role Management**: Manage user roles and permissions
- **Authentication Events**: View and inspect login/logout events

### 📖 Story Library Curation
- **Browse Stories**: View all AI-generated stories
- **Flagged Stories**: Review stories flagged by safety layer
- **Content Metrics**: Dashboard with story statistics
- **Approval Workflow**: Approve or reject flagged content
- **Story Deletion**: Remove inappropriate stories

### 📊 Monitoring Data Management
- **Paired Devices**: View and unpair connected child devices
- **App Limits**: Manage daily app usage restrictions
- **Routines**: Configure bedtimes, homework times, etc.
- **Command Queue**: Execute pending commands to devices
- **Activity Logs**: View and export user/app activity

### 🐳 Container Health Supervision
- **System Overview**: Overall platform health and resource usage
- **Container Status**: Real-time status of all services
- **Health Checks**: Individual container health metrics
- **Container Control**: Restart, stop, or start containers
- **Log Viewer**: Stream and review container logs

## API Endpoints

### Authentication
- `POST /admin/auth/login` - Admin login

### Keycloak Management
- `GET /admin/keycloak/users` - List users
- `POST /admin/keycloak/users` - Create user
- `PUT /admin/keycloak/users/:userId` - Update user
- `DELETE /admin/keycloak/users/:userId` - Delete user
- `POST /admin/keycloak/users/:userId/reset-password` - Reset password
- `GET /admin/keycloak/roles` - List roles
- `GET /admin/keycloak/events` - View auth events

### Story Management
- `GET /admin/stories` - List stories
- `GET /admin/stories/flagged` - View flagged stories
- `GET /admin/stories/metrics` - Get content metrics
- `POST /admin/stories/:storyId/flag` - Flag story
- `POST /admin/stories/:storyId/approve-flag` - Approve flagged story
- `POST /admin/stories/:storyId/reject-flag` - Reject flagged story
- `DELETE /admin/stories/:storyId` - Delete story

### Monitoring Management
- `GET /admin/monitoring/devices` - List paired devices
- `POST /admin/monitoring/devices/:deviceId/unpair` - Unpair device
- `GET /admin/monitoring/app-limits` - List app limits
- `GET /admin/monitoring/routines` - List routines
- `GET /admin/monitoring/command-queue` - List pending commands
- `GET /admin/monitoring/activity-logs` - View activity logs

### Container Management
- `GET /admin/containers` - List containers
- `GET /admin/containers/system/health` - System health
- `POST /admin/containers/:containerName/restart` - Restart container
- `POST /admin/containers/:containerName/stop` - Stop container
- `POST /admin/containers/:containerName/start` - Start container
- `GET /admin/containers/:containerName/logs` - Get container logs

## Troubleshooting

### Dashboard won't connect to backend
1. Check backend is running on port 3000
2. Verify CORS is enabled: `CORS_ORIGINS: "*"` in docker-compose.yml
3. Check browser console for detailed errors

### Keycloak endpoints returning 401
1. Verify Keycloak admin credentials in .env
2. Check Keycloak is running and accessible
3. Verify `KEYCLOAK_CLIENT_SECRET` matches your Keycloak configuration

### Container management not working
1. Ensure Docker socket is accessible: `/var/run/docker.sock`
2. Verify Docker permissions for the container user
3. Check `DOCKER_SOCKET` environment variable

### Story library showing no data
1. Verify storyteller service is running
2. Check storyteller database has data in `stories` table
3. Verify `STORYTELLER_API_URL` in .env

## Support

For issues or feature requests, refer to the main project documentation or create an issue in the repository.
