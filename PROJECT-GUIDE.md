# 🚀 NestJS Core Service - Complete Project Guide

## 📋 Table of Contents
1. [Project Overview](#-project-overview)
2. [Architecture Diagram](#-architecture-diagram)
3. [Docker Setup](#-docker-setup)
4. [Database Connection (TypeORM)](#-database-connection-typeorm)
5. [Authentication Module](#-authentication-module)
6. [Parent Entity Module](#-parent-entity-module)
7. [App Module - The Heart](#-app-module---the-heart)
8. [How Everything Connects](#-how-everything-connects)
9. [Request Flow Example](#-request-flow-example)

---

## 🎯 Project Overview

This is a **NestJS microservice** called `core-service` that provides:
- **JWT Authentication** using Keycloak
- **PostgreSQL Database** with TypeORM
- **Parent Entity Management** for the kids-app system
- **Docker containerization** for easy deployment

### Tech Stack
- **Framework**: NestJS v11
- **Language**: TypeScript
- **Database**: PostgreSQL 15
- **ORM**: TypeORM
- **Authentication**: Passport + JWT + Keycloak
- **Containerization**: Docker & Docker Compose

---

## 🏗️ Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      Docker Host                            │
│                                                             │
│  ┌─────────────────┐          ┌──────────────────────┐    │
│  │  PostgreSQL     │          │   Core Service       │    │
│  │  Container      │◄─────────│   (NestJS)          │    │
│  │                 │  Port    │                      │    │
│  │  Port: 5433     │  5432    │   Port: 3000        │    │
│  └─────────────────┘          └──────────────────────┘    │
│         │                              │                   │
└─────────┼──────────────────────────────┼───────────────────┘
          │                              │
          │ (pgAdmin)                    │ (API Requests)
          ▼                              ▼
    localhost:5433                 localhost:3000
```

---

## 🐳 Docker Setup

### File: `docker-compose.yml`

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15
    container_name: kids-postgres
    restart: always
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: admin
      POSTGRES_DB: kidsdb
    ports:
      - "5433:5432"  # Host:Container (5433 to avoid local PostgreSQL conflict)
    volumes:
      - postgres_data:/var/lib/postgresql/data

  core-service:
    build: ./core-service
    container_name: core-service
    restart: always
    depends_on:
      - postgres
    environment:
      DB_HOST: postgres       # Uses Docker service name
      DB_PORT: 5432          # Internal Docker port
      DB_USER: admin
      DB_PASSWORD: admin
      DB_NAME: kidsdb
    ports:
      - "3000:3000"

volumes:
  postgres_data:  # Persistent storage for database
```

### Key Points:
- **PostgreSQL**: Exposed on `localhost:5433` (changed from 5432 to avoid conflicts)
- **Core Service**: Exposed on `localhost:3000`
- **Network**: Docker creates an internal network where services communicate
- **Volumes**: Database data persists even if container is removed

---

## 🗄️ Database Connection (TypeORM)

### In AppModule

TypeORM connects your NestJS application to PostgreSQL.

```typescript
TypeOrmModule.forRoot({
  type: 'postgres',                          // Database type
  host: process.env.DB_HOST,                 // 'postgres' (Docker service name)
  port: Number(process.env.DB_PORT),         // 5432 (internal Docker port)
  username: process.env.DB_USER,             // 'admin'
  password: process.env.DB_PASSWORD,         // 'admin'
  database: process.env.DB_NAME,             // 'kidsdb'
  autoLoadEntities: true,                    // Automatically load all entities
  synchronize: true,                         // Auto-create tables (DEV ONLY!)
})
```

### What `autoLoadEntities` does:
- Automatically finds all entities registered in modules
- No need to manually list entities in the array

### What `synchronize: true` does:
- Automatically creates/updates database tables based on your entities
- ⚠️ **NEVER use in production** - it can drop columns/tables!
- Great for development

---

## 🔐 Authentication Module

### Purpose
Validates JWT tokens from Keycloak to protect API endpoints.

### File Structure
```
src/auth/
  ├── auth.module.ts           # Registers authentication module
  ├── jwt.strategy.ts          # Validates JWT tokens
  └── jwt-auth/
      └── jwt-auth.guard.ts    # Guard to protect routes
```

---

### 1. `auth.module.ts`

```typescript
import { Module } from '@nestjs/common';
import { PassportModule } from '@nestjs/passport';
import { JwtStrategy } from './jwt.strategy';
import { JwtAuthGuard } from './jwt-auth/jwt-auth.guard';

@Module({
  imports: [
    PassportModule.register({ defaultStrategy: 'jwt' })  // Use JWT as default
  ],
  providers: [JwtStrategy, JwtAuthGuard],
  exports: [PassportModule, JwtAuthGuard],  // Make available to other modules
})
export class AuthModule {}
```

**What it does:**
- Registers Passport with JWT strategy
- Provides `JwtStrategy` and `JwtAuthGuard` to the app
- Exports them so other modules can use authentication

---

### 2. `jwt.strategy.ts`

```typescript
import { Injectable } from '@nestjs/common';
import { PassportStrategy } from '@nestjs/passport';
import { ExtractJwt, Strategy } from 'passport-jwt';
import * as jwksRsa from 'jwks-rsa';

@Injectable()
export class JwtStrategy extends PassportStrategy(Strategy) {
  constructor() {
    super({
      // Extract JWT from Authorization header: "Bearer <token>"
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      
      // Expected audience in JWT
      audience: 'account',
      
      // Who issued the token (your Keycloak server)
      issuer: 'http://localhost:8080/realms/kids-app',
      
      // Encryption algorithm
      algorithms: ['RS256'],
      
      // Fetch public keys from Keycloak to verify token signature
      secretOrKeyProvider: jwksRsa.passportJwtSecret({
        cache: true,
        rateLimit: true,
        jwksRequestsPerMinute: 5,
        jwksUri: 'http://localhost:8080/realms/kids-app/protocol/openid-connect/certs',
      }),
    });
  }

  // Called after token is validated
  async validate(payload: any) {
    return payload;  // Adds payload to request.user
  }
}
```

**What it does:**
1. Extracts JWT from the `Authorization` header
2. Validates the token using Keycloak's public keys (JWKS)
3. Checks issuer, audience, and algorithm
4. If valid, adds decoded JWT payload to `request.user`

**JWT Payload Example:**
```json
{
  "sub": "123e4567-e89b-12d3-a456-426614174000",  // User ID
  "preferred_username": "john_doe",
  "email": "john@example.com",
  "realm_access": {
    "roles": ["parent", "user"]
  }
}
```

---

### 3. `jwt-auth.guard.ts`

```typescript
import { Injectable } from '@nestjs/common';
import { AuthGuard } from '@nestjs/passport';

@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {}
```

**What it does:**
- Simple wrapper around Passport's `AuthGuard`
- Used with `@UseGuards(JwtAuthGuard)` to protect routes
- Automatically triggers the JWT validation flow

---

## 👨‍👧 Parent Entity Module

### Purpose
Represents a **Parent** user in the system, storing their Keycloak ID and username.

### File Structure
```
src/parent/
  ├── parent.entity.ts        # Database table definition
  ├── parent.module.ts        # Module configuration
  ├── parent.service.ts       # Business logic (empty for now)
  └── parent.controller.ts    # API endpoints (empty for now)
```

---

### 1. `parent.entity.ts`

```typescript
import { Entity, PrimaryGeneratedColumn, Column } from 'typeorm';

@Entity('parent')  // Table name in PostgreSQL
export class Parent {
  
  @PrimaryGeneratedColumn('uuid')
  id: string;  // Auto-generated UUID (primary key)

  @Column({ unique: true })
  keycloakId: string;  // Stores JWT 'sub' (unique user ID from Keycloak)

  @Column()
  username: string;  // User's display name
}
```

**Database Table Created:**
```sql
CREATE TABLE parent (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  keycloakId VARCHAR NOT NULL UNIQUE,
  username VARCHAR NOT NULL
);
```

**Key Points:**
- `@Entity('parent')` → Creates `parent` table
- `@PrimaryGeneratedColumn('uuid')` → Auto-generates UUIDs for new rows
- `@Column({ unique: true })` → Ensures no duplicate `keycloakId`
- `synchronize: true` in AppModule automatically creates this table

---

### 2. `parent.module.ts`

```typescript
import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { Parent } from './parent.entity';
import { ParentService } from './parent.service';
import { ParentController } from './parent.controller';

@Module({
  imports: [
    TypeOrmModule.forFeature([Parent])  // Register Parent entity
  ],
  providers: [ParentService],
  controllers: [ParentController],
  exports: [ParentService],  // Other modules can use ParentService
})
export class ParentModule {}
```

**What it does:**
1. `TypeOrmModule.forFeature([Parent])` → Registers the `Parent` entity
   - Makes `ParentRepository` available for dependency injection
2. Provides `ParentService` for business logic
3. Registers `ParentController` for HTTP endpoints
4. Exports `ParentService` so other modules can use it

---

### 3. `parent.service.ts`

```typescript
import { Injectable } from '@nestjs/common';

@Injectable()
export class ParentService {}
```

**Current State:** Empty (ready for future logic like creating/finding parents)

**Future Methods Example:**
```typescript
@Injectable()
export class ParentService {
  constructor(
    @InjectRepository(Parent)
    private parentRepository: Repository<Parent>,
  ) {}

  async findByKeycloakId(keycloakId: string): Promise<Parent> {
    return this.parentRepository.findOne({ where: { keycloakId } });
  }

  async create(keycloakId: string, username: string): Promise<Parent> {
    const parent = this.parentRepository.create({ keycloakId, username });
    return this.parentRepository.save(parent);
  }
}
```

---

### 4. `parent.controller.ts`

```typescript
import { Controller } from '@nestjs/common';

@Controller('parent')
export class ParentController {}
```

**Current State:** Empty (ready for future endpoints)

**Future Endpoints Example:**
```typescript
@Controller('parent')
export class ParentController {
  constructor(private parentService: ParentService) {}

  @Get('me')
  @UseGuards(JwtAuthGuard)
  async getMyProfile(@Req() req) {
    return this.parentService.findByKeycloakId(req.user.sub);
  }
}
```

---

## 🎯 App Module - The Heart

### File: `app.module.ts`

```typescript
import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { AppController } from './app.controller';
import { AuthModule } from './auth/auth.module';
import { ParentModule } from './parent/parent.module';

@Module({
  imports: [
    AuthModule,        // Import authentication functionality

    TypeOrmModule.forRoot({
      type: 'postgres',
      host: process.env.DB_HOST,
      port: Number(process.env.DB_PORT),
      username: process.env.DB_USER,
      password: process.env.DB_PASSWORD,
      database: process.env.DB_NAME,
      autoLoadEntities: true,  // Auto-load entities from modules
      synchronize: true,       // Auto-create tables (dev only!)
    }),

    ParentModule,      // Import parent entity functionality
  ],
  controllers: [AppController],
})
export class AppModule {}
```

**What it does:**
1. **Imports AuthModule** → Makes JWT authentication available app-wide
2. **Configures TypeORM** → Connects to PostgreSQL and auto-creates tables
3. **Imports ParentModule** → Registers the Parent entity and its endpoints
4. **Registers AppController** → Global controller for root endpoints

---

### File: `app.controller.ts`

```typescript
import { Controller, Get, UseGuards, Req } from '@nestjs/common';
import { AuthGuard } from '@nestjs/passport';

@Controller()
export class AppController {

  @Get('parent/me')
  @UseGuards(AuthGuard('jwt'))  // Protected by JWT authentication
  getParent(@Req() req) {
    return {
      parentId: req.user.sub,                      // Keycloak ID
      username: req.user.preferred_username,       // Username
      roles: req.user.realm_access.roles,          // User roles
    };
  }
}
```

**What it does:**
- Provides a test endpoint: `GET /parent/me`
- Protected by JWT authentication
- Returns user info from the JWT token
- `req.user` is populated by `JwtStrategy.validate()`

---

### File: `main.ts`

```typescript
import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  await app.listen(process.env.PORT ?? 3000);
}
bootstrap();
```

**What it does:**
1. Creates a NestJS application using `AppModule`
2. Starts HTTP server on port 3000
3. Entry point of the entire application

---

## 🔄 How Everything Connects

### Module Import Chain

```
main.ts
  └── AppModule
       ├── AuthModule (provides JwtStrategy, JwtAuthGuard)
       ├── TypeOrmModule.forRoot() (connects to PostgreSQL)
       └── ParentModule
            └── TypeOrmModule.forFeature([Parent]) (registers Parent entity)
```

### Dependency Flow

1. **Docker Compose** starts PostgreSQL and NestJS containers
2. **main.ts** bootstraps the application
3. **AppModule** loads:
   - **AuthModule** → Sets up JWT authentication
   - **TypeORM** → Connects to PostgreSQL
   - **ParentModule** → Registers Parent entity with TypeORM
4. **TypeORM** automatically creates `parent` table (because `synchronize: true`)
5. **JwtStrategy** is ready to validate tokens
6. **JwtAuthGuard** can protect routes
7. Application listens on `localhost:3000`

---

## 📨 Request Flow Example

### Scenario: User calls `GET /parent/me`

```
1. Client sends request:
   GET http://localhost:3000/parent/me
   Headers:
     Authorization: Bearer eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...

2. Request hits AppController.getParent()

3. @UseGuards(AuthGuard('jwt')) triggers:
   ├── JwtAuthGuard activates
   ├── JwtStrategy executes:
   │   ├── Extracts JWT from Authorization header
   │   ├── Fetches Keycloak public keys
   │   ├── Verifies token signature
   │   ├── Validates issuer, audience, algorithm
   │   └── Calls validate(payload)
   └── If valid: adds payload to req.user
       If invalid: returns 401 Unauthorized

4. Controller method executes:
   getParent(@Req() req) {
     return {
       parentId: req.user.sub,
       username: req.user.preferred_username,
       roles: req.user.realm_access.roles,
     };
   }

5. Response sent to client:
   {
     "parentId": "123e4567-e89b-12d3-a456-426614174000",
     "username": "john_doe",
     "roles": ["parent", "user"]
   }
```

---

## 🎓 Key NestJS Concepts Explained

### 1. **Modules** (`@Module()`)
- **Purpose**: Organize code into cohesive blocks
- **Like**: Folders that group related functionality
- **Example**: `ParentModule` groups everything related to parents

### 2. **Controllers** (`@Controller()`)
- **Purpose**: Handle HTTP requests and responses
- **Like**: Request handlers in Express
- **Example**: `@Get('parent/me')` handles GET requests to `/parent/me`

### 3. **Services** (`@Injectable()`)
- **Purpose**: Contain business logic
- **Like**: Helper classes that do the work
- **Example**: `ParentService` would query the database

### 4. **Guards** (`@UseGuards()`)
- **Purpose**: Protect routes (authentication, authorization)
- **Like**: Middleware that runs before the route handler
- **Example**: `JwtAuthGuard` checks if user is authenticated

### 5. **Entities** (TypeORM)
- **Purpose**: Define database table structure
- **Like**: Model/schema for your data
- **Example**: `Parent` entity creates `parent` table

### 6. **Dependency Injection**
- **How**: NestJS automatically provides instances when requested
- **Example**: 
  ```typescript
  constructor(private parentService: ParentService) {}
  // NestJS automatically creates and injects ParentService
  ```

---

## 📊 Current Application State

### ✅ What's Implemented:
- ✅ Docker Compose setup (PostgreSQL + NestJS)
- ✅ TypeORM connection to PostgreSQL
- ✅ Parent entity (table auto-created)
- ✅ JWT authentication with Keycloak
- ✅ JwtStrategy to validate tokens
- ✅ JwtAuthGuard to protect routes
- ✅ Test endpoint: `GET /parent/me` (protected)

### ⏳ What's NOT Implemented (Yet):
- ⏳ Creating parent records automatically after login
- ⏳ CRUD operations for parents
- ⏳ DTOs (Data Transfer Objects) for validation
- ⏳ Error handling
- ⏳ Business logic in ParentService
- ⏳ Endpoints in ParentController

---

## 🚀 Testing the Application

### 1. Start the application:
```bash
docker compose up --build
```

### 2. Check if it's running:
```bash
docker compose ps
```

### 3. View database tables:
Connect pgAdmin to `localhost:5433` with credentials `admin/admin`

### 4. Test the protected endpoint:
```bash
# This will fail (401 Unauthorized)
curl http://localhost:3000/parent/me

# This works (with valid JWT from Keycloak)
curl http://localhost:3000/parent/me \
  -H "Authorization: Bearer <your-keycloak-jwt-token>"
```

---

## 📁 Project Structure Summary

```
core-service/
├── src/
│   ├── main.ts                    # Entry point
│   ├── app.module.ts              # Root module
│   ├── app.controller.ts          # Root controller
│   │
│   ├── auth/                      # Authentication module
│   │   ├── auth.module.ts
│   │   ├── jwt.strategy.ts        # JWT validation logic
│   │   └── jwt-auth/
│   │       └── jwt-auth.guard.ts  # Route protection
│   │
│   └── parent/                    # Parent entity module
│       ├── parent.entity.ts       # Database table definition
│       ├── parent.module.ts       # Module config
│       ├── parent.service.ts      # Business logic (empty)
│       └── parent.controller.ts   # API endpoints (empty)
│
├── docker-compose.yml             # Docker orchestration
├── Dockerfile                     # NestJS container config
└── package.json                   # Dependencies
```

---

## 🎯 Next Steps for Learning

1. **Add business logic to ParentService**:
   - Create method to find parent by Keycloak ID
   - Create method to create new parent

2. **Add DTOs** (Data Transfer Objects):
   - Validate incoming request data
   - Use `class-validator` and `class-transformer`

3. **Connect JWT to Parent creation**:
   - After successful login, automatically create Parent record
   - Use JWT `sub` as `keycloakId`

4. **Add more entities**:
   - Child entity (with relation to Parent)
   - Task entity, etc.

5. **Learn TypeORM relations**:
   - One-to-Many (Parent → Children)
   - Many-to-Many, etc.

---

## 📚 Useful Resources

- [NestJS Documentation](https://docs.nestjs.com/)
- [TypeORM Documentation](https://typeorm.io/)
- [Passport JWT Strategy](http://www.passportjs.org/packages/passport-jwt/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)

---

## 🙋‍♂️ Questions?

If you're confused about any part:
1. Start from `main.ts` and follow the imports
2. Read the NestJS "First Steps" documentation
3. Experiment by adding console.log() statements
4. Use pgAdmin to see database changes in real-time

**Remember**: NestJS uses Dependency Injection heavily - the framework automatically creates and provides instances when you need them!
