# Admin Dashboard - Backend Integration Guide

## Overview
The Admin Dashboard connects to the core-service backend for managing:
- **Keycloak** - User and authentication management
- **Story Library** - AI-generated story curation and safety review
- **Monitoring Data** - Device management, app limits, routines, and activity logs
- **Container Health** - Docker container status and management

## Backend Services Integration

### 1. Keycloak Admin API Module (`keycloak-admin.service.ts`)
Handles all Keycloak administration through the Keycloak Admin REST API.

**Configuration Required:**
```env
KEYCLOAK_URL=http://localhost:8080
KEYCLOAK_REALM=kids-app
KEYCLOAK_ADMIN=admin
KEYCLOAK_ADMIN_PASSWORD=admin
KEYCLOAK_CLIENT_ID=admin-cli
KEYCLOAK_CLIENT_SECRET=your-secret-key (optional)
```

**Endpoints:**
- `GET /admin/keycloak/users` - List all users
- `POST /admin/keycloak/users` - Create new user
- `PUT /admin/keycloak/users/:userId` - Update user
- `PUT /admin/keycloak/users/:userId/disable` - Disable user account
- `PUT /admin/keycloak/users/:userId/enable` - Enable user account
- `DELETE /admin/keycloak/users/:userId` - Delete user
- `POST /admin/keycloak/users/:userId/reset-password` - Reset password
- `GET /admin/keycloak/roles` - List all roles
- `POST /admin/keycloak/roles` - Create new role
- `POST /admin/keycloak/users/:userId/roles/:roleId` - Assign role to user
- `GET /admin/keycloak/events` - List authentication events

### 2. Story Admin API Module (`story-admin.service.ts`)
Manages AI-generated story library and content safety reviews.

**Data Source:** Storyteller database (PostgreSQL)

**TODO Implementation:**
- Connect to `stories` table in storyteller-postgres
- Connect to `flagged_stories` table for safety reviews
- Implement story deletion (soft delete or archive)
- Implement flag/approve/reject workflow

**Endpoints:**
- `GET /admin/stories` - List all stories with pagination
- `GET /admin/stories/flagged` - List flagged stories awaiting review
- `GET /admin/stories/metrics` - Get content metrics
- `POST /admin/stories/:storyId/flag` - Flag story for review
- `POST /admin/stories/:storyId/approve-flag` - Approve flagged story
- `POST /admin/stories/:storyId/reject-flag` - Reject flagged story (delete)
- `DELETE /admin/stories/:storyId` - Delete story

### 3. Monitoring Admin API Module (`monitoring-admin.service.ts`)
Manages operational data from the monitoring service.

**Data Source:** Django monitoring service (PostgreSQL)

**TODO Implementation:**
- Connect to django-monitoring-new API or database
- Tables to integrate:
  - `paired_devices` - Connected child app devices
  - `app_limits` - Daily/hourly app usage limits per device
  - `routines` - Scheduled routines (e.g., bedtime, homework)
  - `command_queue` - Pending commands to send to devices
  - `activity_logs` - User/app activity logs

**Endpoints:**
- `GET /admin/monitoring/devices` - List paired devices
- `POST /admin/monitoring/devices/:deviceId/unpair` - Unpair device
- `GET /admin/monitoring/app-limits` - List app usage limits
- `GET /admin/monitoring/routines` - List routines
- `GET /admin/monitoring/command-queue` - List pending commands
- `POST /admin/monitoring/command-queue/:commandId/execute` - Execute command
- `GET /admin/monitoring/activity-logs` - List activity logs
- `GET /admin/monitoring/activity-logs/export` - Export logs (CSV/JSON)

### 4. Container Admin API Module (`container-admin.service.ts`)
Monitors and controls Docker containers running the platform services.

**TODO Implementation:**
- Integrate with Docker daemon via Docker API or docker-compose
- Query container status, health, resource usage
- Execute restart/stop/start commands
- Stream container logs

**Containers Managed:**
- `kids-postgres` - Main application database
- `kids-keycloak` - Identity provider
- `core-service` - Main API server
- `storyteller-postgres` - Story database
- `storyteller-ai` - Story generation service
- `storyteller-langgraph` - LangGraph pipeline

**Endpoints:**
- `GET /admin/containers` - List all containers with status
- `GET /admin/containers/system/health` - Overall system health
- `GET /admin/containers/:containerName/health` - Individual container health
- `POST /admin/containers/:containerName/restart` - Restart container
- `POST /admin/containers/:containerName/stop` - Stop container
- `POST /admin/containers/:containerName/start` - Start container
- `GET /admin/containers/:containerName/logs` - Get container logs

## Authentication

The dashboard uses JWT tokens for authentication. Admin users must:

1. Login via `POST /admin/auth/login` with email/password
2. Receive JWT token valid for 24 hours
3. Send token in `Authorization: Bearer <token>` header for all requests

**Configuration:**
```env
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=secure-password-here
ADMIN_JWT_SECRET=your-jwt-secret-key-here
```

## Implementing Missing Connections

### Story Admin - Connect to Storyteller Database
```typescript
// In story-admin.service.ts, inject TypeOrmModule for storyteller database
import { InjectRepository } from '@nestjs/typeorm'
import { Repository } from 'typeorm'
import { GeneratedStory } from '../story/entities/generated-story.entity'

export class StoryAdminService {
  constructor(
    @InjectRepository(GeneratedStory)
    private storyRepository: Repository<GeneratedStory>,
  ) {}

  async listStories(limit, offset) {
    return this.storyRepository.find({ take: limit, skip: offset })
  }
}
```

### Monitoring Admin - Connect to Django Service
```typescript
// Option 1: HTTP API calls
const response = await this.httpService
  .get(`${this.monitoringUrl}/api/devices/`, { headers })
  .toPromise()

// Option 2: Direct database connection if using same PostgreSQL
import { InjectConnection } from '@nestjs/typeorm'
import { Connection } from 'typeorm'

@InjectConnection('monitoring')
private monitoringConnection: Connection
```

### Container Admin - Integrate with Docker
```typescript
// Install docker package
// npm install dockerode

import Docker from 'dockerode'

const docker = new Docker({ socketPath: '/var/run/docker.sock' })
const containers = await docker.listContainers()
```

## Security Considerations

- [ ] Implement AdminGuard on all admin endpoints (currently commented out)
- [ ] Add request validation DTOs for all POST/PUT endpoints
- [ ] Implement audit logging for sensitive operations
- [ ] Add rate limiting for login attempts
- [ ] Validate all external service connections (Keycloak, monitoring, docker)
- [ ] Use environment variables for all credentials
- [ ] Implement CORS policy for frontend domain only

## Testing the Admin Dashboard

1. **Start backend:**
   ```bash
   cd core-service
   npm install
   npm run start:dev
   ```

2. **Start frontend:**
   ```bash
   cd dashboard_admin
   npm install
   npm run dev
   ```

3. **Test login:**
   - Email: `admin@example.com`
   - Password: `admin` (set in .env)

4. **Test endpoints with curl:**
   ```bash
   # Login
   curl -X POST http://localhost:3000/admin/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email":"admin@example.com","password":"admin"}'

   # List users (using token from login)
   curl -X GET http://localhost:3000/admin/keycloak/users \
     -H "Authorization: Bearer <token>"
   ```

## Next Steps

1. **Implement database connections** for story, monitoring, and container modules
2. **Add AdminGuard** to protect endpoints
3. **Create validation DTOs** for request payloads
4. **Implement audit logging** for compliance
5. **Add error handling** and user-friendly error messages
6. **Set up proper configuration management** (.env files per environment)
7. **Add comprehensive test coverage** for all admin endpoints
