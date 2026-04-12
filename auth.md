I'm in Ask mode, which is read-only, so I cannot create files directly. However, I can provide you with the complete markdown documentation that you can save yourself. Here's the content:

```markdown
# Core Service API Documentation

## Overview
The core service is a NestJS backend that manages parent-child relationships, device authentication, and pairing sessions. It integrates with Keycloak for parent authentication and provides JWT-based device authentication for child devices.

---

## 1. Token Validation

### Keycloak Parent Authentication (RS256)

The core service validates parent access tokens issued by Keycloak using RS256 (asymmetric) signature verification with JWKS.

**Strategy Implementation** (`jwt.strategy.ts`):
```typescript
@Injectable()
export class JwtStrategy extends PassportStrategy(Strategy) {
  constructor(private readonly configService: ConfigService) {
    super({
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      audience: configService.getOrThrow<string>('JWT_AUDIENCE'),
      issuer: configService.getOrThrow<string>('KEYCLOAK_ISSUER'),
      algorithms: ['RS256'],
      secretOrKeyProvider: jwksRsa.passportJwtSecret({
        cache: true,
        rateLimit: true,
        jwksRequestsPerMinute: 5,
        jwksUri: configService.getOrThrow<string>('KEYCLOAK_JWKS_URI'),
      }),
    });
  }

  validate(payload: Record<string, unknown>): AuthenticatedUser {
    return {
      sub: payload['sub'] as string,
      preferredUsername: payload['preferred_username'] as string,
    };
  }
}
```

**Authentication Guard** (`jwt-auth.guard.ts`):
```typescript
@Injectable()
export class JwtAuthGuard extends AuthGuard('jwt') {}
```

**Configuration Requirements**:
- `KEYCLOAK_ISSUER`: Base URL of Keycloak server
- `KEYCLOAK_JWKS_URI`: JWKS endpoint URL (usually `{ISSUER}/protocol/openid-connect/certs`)
- `JWT_AUDIENCE`: Expected audience claim in token

**Extracted Claims**:
- `sub`: Keycloak user ID (oid)
- `preferred_username`: Parent username

### Device Authentication (HS256)

Device tokens use symmetric encryption (HS256) with a shared secret for child device authentication.

**Device JWT Strategy** (`device-jwt.strategy.ts`):
```typescript
export interface DeviceJwtPayload {
  deviceId: string;
  childId: string;
  parentId: string;
}

@Injectable()
export class DeviceJwtStrategy extends PassportStrategy(Strategy, 'device-jwt') {
  constructor(private readonly configService: ConfigService) {
    super({
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      secretOrKey: configService.getOrThrow<string>('DEVICE_JWT_SECRET'),
      algorithms: ['HS256'],
    });
  }

  validate(payload: DeviceJwtPayload): DeviceJwtPayload {
    return {
      deviceId: payload.deviceId,
      childId: payload.childId,
      parentId: payload.parentId,
    };
  }
}
```

**Configuration**:
- `DEVICE_JWT_SECRET`: Shared secret for device token signing
- `DEVICE_ACCESS_TOKEN_TTL`: Access token expiration (e.g., "15m")
- `DEVICE_REFRESH_TOKEN_TTL`: Refresh token expiration (e.g., "7d")

---

## 2. User Roles & Relationships

### Parent Entity

Parents are linked to Keycloak and can have multiple children.

**Parent Entity** (`parent.entity.ts`):
```typescript
export class Parent {
  readonly id: string;
  readonly keycloakId: string;
  readonly username: string;
  readonly createdAt: Date;
  readonly updatedAt: Date;
  readonly children: Child[];

  constructor(params: {
    id: string;
    keycloakId: string;
    username: string;
    createdAt: Date;
    updatedAt: Date;
    children?: Child[];
  }) {
    this.id = params.id;
    this.keycloakId = params.keycloakId;
    this.username = params.username;
    this.createdAt = params.createdAt;
    this.updatedAt = params.updatedAt;
    this.children = params.children ?? [];
  }
}
```

**ORM Entity** (`parent.orm-entity.ts`):
```typescript
@Entity('parent')
export class ParentOrmEntity {
  @PrimaryGeneratedColumn('uuid')
  id!: string;

  @Column({ name: 'keycloak_id', type: 'varchar', unique: true })
  keycloakId!: string;

  @Column({ type: 'varchar' })
  username!: string;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;

  @OneToMany(() => ChildOrmEntity, (child) => child.parent)
  children!: ChildOrmEntity[];
}
```

### Child Entity

Children belong to a parent and have status lifecycle (pending_link → active → disabled).

**Child Entity** (`child.entity.ts`):
```typescript
export class Child {
  readonly id: string;
  readonly name: string;
  readonly age: number;
  readonly avatarId: AvatarId;
  readonly createdAt: Date;
  readonly updatedAt: Date;
  readonly parentId: string;
  // status is intentionally NOT readonly — lifecycle transitions mutate it
  status: ChildStatus;

  constructor(params: {
    id: string;
    name: string;
    age: number;
    avatarId: AvatarId;
    createdAt: Date;
    updatedAt: Date;
    parentId: string;
    status: ChildStatus;
  }) {
    this.id = params.id;
    this.name = params.name;
    this.age = params.age;
    this.avatarId = params.avatarId;
    this.createdAt = params.createdAt;
    this.updatedAt = params.updatedAt;
    this.parentId = params.parentId;
    this.status = params.status;
  }

  activate(): void {
    if (this.status.getValue() === 'disabled') {
      throw new Error('Cannot activate a disabled child');
    }
    this.status = ChildStatus.active();
  }

  disable(): void {
    this.status = ChildStatus.disabled();
  }
}
```

### Retrieve Parent Profile & Children

**Endpoint**: `GET /parent/me`

**Guard**: `JwtAuthGuard` (requires Keycloak JWT)

**Controller** (`parent.controller.ts`):
```typescript
@Get('me')
@UseGuards(JwtAuthGuard)
async getMyProfile(@Req() req: AuthenticatedRequest): Promise<ParentResponseDto> {
  const parent = await this.getParentProfileUseCase.execute({
    keycloakId: req.user.sub,
    username: req.user.preferredUsername,
  });
  return this.toParentResponse(parent);
}
```

**Response DTO** (parent-response.dto.ts):
```typescript
@Exclude()
export class ParentResponseDto {
  @Expose()
  id!: string;

  @Expose()
  username!: string;

  @Expose()
  createdAt!: Date;

  @Expose()
  @Type(() => ChildResponseDto)
  children!: ChildResponseDto[];

  // keycloakId is intentionally NOT exposed
}
```

**Child Response DTO** (child-response.dto.ts):
```typescript
@Exclude()
export class ChildResponseDto {
  @Expose()
  id!: string;

  @Expose()
  name!: string;

  @Expose()
  age!: number;

  @Expose()
  avatarId!: string;

  @Expose()
  createdAt!: Date;

  @Expose()
  status!: string; // 'pending_link' | 'active' | 'disabled'

  @Expose()
  parentId!: string;
}
```

**Example Response**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "jane_doe",
  "createdAt": "2026-03-20T10:30:00Z",
  "children": [
    {
      "id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
      "name": "Alice",
      "age": 8,
      "avatarId": "avatar_1",
      "status": "active",
      "createdAt": "2026-03-21T14:22:00Z",
      "parentId": "550e8400-e29b-41d4-a716-446655440000"
    }
  ]
}
```

### Child Status Lifecycle

**Valid States**:
- `pending_link`: Child profile created but not yet paired with a device
- `active`: Child device is paired and active
- `disabled`: Parent has disabled the child account

---

## 3. Device Registration & Pairing

### Device Entity

Devices represent a child's active device instance. Only one device can be active per child.

**Device Entity** (device.entity.ts):
```typescript
export type DeviceStatus = 'active' | 'revoked';

export class Device {
  readonly id: string;
  readonly childId: string;
  readonly parentId: string;
  readonly createdAt: Date;

  // Mutable lifecycle fields
  status: DeviceStatus;
  revokedAt?: Date;
  /** Public token ID — stored in plaintext for indexed lookup. */
  refreshTokenId?: string;
  /** Hash of the token secret — never store the secret itself. */
  refreshTokenHash?: string;

  constructor(params: {
    id: string;
    childId: string;
    parentId: string;
    status: DeviceStatus;
    createdAt: Date;
    revokedAt?: Date;
    refreshTokenId?: string;
    refreshTokenHash?: string;
  }) {
    if (params.status !== 'active' && params.status !== 'revoked') {
      throw new Error(`Invalid device status: "${params.status}"`);
    }
    this.id = params.id;
    this.childId = params.childId;
    this.parentId = params.parentId;
    this.status = params.status;
    this.createdAt = params.createdAt;
    this.revokedAt = params.revokedAt;
    this.refreshTokenId = params.refreshTokenId;
    this.refreshTokenHash = params.refreshTokenHash;
  }

  /** Revoke this device. Idempotent — revoking an already-revoked device is a no-op. */
  revoke(): void {
    if (this.status === 'revoked') {
      return;
    }
    this.status = 'revoked';
    this.revokedAt = new Date();
  }
}
```

### Pairing Flow

#### Step 1: Parent Initiates Pairing Session

**Endpoint**: `POST /parent/me/children/:childId/pairing-session`

**Guard**: `JwtAuthGuard` (requires Keycloak JWT)

**Controller**:
```typescript
@Post('me/children/:childId/pairing-session')
@UseGuards(JwtAuthGuard)
@HttpCode(HttpStatus.CREATED)
async initiatePairing(
  @Req() req: AuthenticatedRequest,
  @Param('childId') childId: string,
) {
  const result = await this.initiatePairingSessionUseCase.execute({
    keycloakId: req.user.sub,
    username: req.user.preferredUsername,
    childId,
  });
  return {
    sessionId: result.sessionId,
    code: result.code,
    expiresAt: result.expiresAt,
  };
}
```

**Response**:
```json
{
  "sessionId": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
  "code": "123456",
  "expiresAt": "2026-03-23T12:15:00Z"
}
```

#### Step 2: Child Device Completes Pairing

**Endpoint**: `POST /pairing/complete`

**No Guard**: The 6-digit pairing code is the only credential

**DTO** (`complete-pairing.dto.ts`):
```typescript
export class CompletePairingDto {
  @IsString()
  code!: string;
}
```

**Controller** (pairing.controller.ts):
```typescript
@Post('complete')
@HttpCode(HttpStatus.OK)
async complete(@Body() dto: CompletePairingDto) {
  const result = await this.completePairingUseCase.execute({
    code: dto.code,
  });

  // Fetch child profile to include in response
  const child = await this.childRepo.findByIdAndParentId(result.childId, result.parentId);
  if (!child) {
    throw new HttpException(
      { code: 'CHILD_NOT_FOUND', message: 'Child profile not found' },
      HttpStatus.NOT_FOUND,
    );
  }
  
  return {
    accessToken: result.accessToken,
    refreshToken: result.refreshToken,
    deviceId: result.deviceId,
    childProfile: {
      id: child.id,
      name: child.name,
      age: child.age,
      avatarId: child.avatarId.toString(),
      status: child.status.getValue(),
      createdAt: child.createdAt.toISOString(),
      parentId: child.parentId,
    },
  };
}
```

**Use Case** (complete-pairing.use-case.ts):
```typescript
export interface CompletePairingResult {
  accessToken: string;
  refreshToken: string;
  deviceId: string;
  childId: string;
  parentId: string;
}

@Injectable()
export class CompletePairingUseCase {
  async execute(command: CompletePairingCommand): Promise<CompletePairingResult> {
    const now = new Date();

    // 1. Hash the submitted code and look up the session
    const codeHash = this.cryptoService.deterministicHash(command.code);
    const session = await this.sessionRepo.findPendingByCodeHash(codeHash);

    if (!session) {
      throw new HttpException(
        { code: 'PAIRING_CODE_INVALID', message: 'Pairing code is invalid or has already been used' },
        HttpStatus.BAD_REQUEST,
      );
    }

    // 2. Check expiry
    if (session.isExpired(now)) {
      await this.sessionRepo.markExpired(session.id);
      throw new HttpException(
        { code: 'PAIRING_CODE_EXPIRED', message: 'Pairing code has expired — please request a new one' },
        HttpStatus.GONE,
      );
    }

    // 3. Generate refresh token (tokenId.secret pattern)
    const tokenId = this.cryptoService.generateRandomToken(16);
    const secret  = this.cryptoService.generateRandomToken(32);
    const refreshToken = `${tokenId}.${secret}`;
    const refreshTokenHash = this.cryptoService.hash(secret);

    const deviceId = randomUUID();

    // 4. Atomic transaction
    let savedDevice!: Device;

    await this.dataSource.transaction(async (manager) => {
      // Revoke any currently active device for this child
      await this.deviceRepo.revokeActiveByChildId(session.childId, manager);

      // Create and persist the new active device
      const newDevice = new Device({
        id: deviceId,
        childId: session.childId,
        parentId: session.parentId,
        status: 'active',
        createdAt: now,
        refreshTokenId: tokenId,
        refreshTokenHash,
      });
      savedDevice = await this.deviceRepo.save(newDevice, manager);

      // Mark session completed
      session.complete();
      await this.sessionRepo.save(session, manager);

      // Promote child from pending_link → active
      await this.childRepo.activateById(session.childId, manager);
    });

    // 5. Sign access token
    const accessToken = this.tokenService.signDeviceAccessToken({
      deviceId,
      childId: savedDevice.childId,
      parentId: savedDevice.parentId,
    });

    return { accessToken, refreshToken, deviceId, childId: session.childId, parentId: session.parentId };
  }
}
```

**Response**:
```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refreshToken": "tE9xK2mN5pLq7.vW3aB8cD1eF4gH6iJ0kL2mN5oP8qR1sT4u",
  "deviceId": "7c8d9e0f-1a2b-43c5-a6d7-e8f90a1b2c3d",
  "childProfile": {
    "id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
    "name": "Alice",
    "age": 8,
    "avatarId": "avatar_1",
    "status": "active",
    "createdAt": "2026-03-21T14:22:00Z",
    "parentId": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

#### Step 3: Device Token Refresh

**Endpoint**: `POST /device/refresh`

**No Guard**: The refresh token itself is the credential

**Controller** (`device.controller.ts`):
```typescript
@Post('refresh')
@HttpCode(HttpStatus.OK)
async refresh(@Headers('authorization') authHeader: string | undefined) {
  const token = this.extractBearer(authHeader);
  const result = await this.refreshDeviceTokenUseCase.execute({
    rawRefreshToken: token,
  });
  return {
    accessToken: result.accessToken,
    refreshToken: result.refreshToken,
  };
}

private extractBearer(authHeader: string | undefined): string {
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    throw new HttpException(
      { code: 'REFRESH_TOKEN_MISSING', message: 'Authorization: Bearer <token> header is required' },
      HttpStatus.UNAUTHORIZED,
    );
  }
  return authHeader.slice(7).trim();
}
```

**Response**:
```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refreshToken": "aB3xY9mL2pV7.cW8dF1eK4gN6jO9pQ2rS5tU8vW1xY4z"
}
```

### Token Service

**Token Service** (`token.service.ts`):
```typescript
@Injectable()
export class TokenService {
  constructor(
    private readonly jwtService: JwtService,
    private readonly configService: ConfigService,
  ) {}

  signDeviceAccessToken(payload: DeviceAccessTokenPayload): string {
    const options: JwtSignOptions = {
      expiresIn: this.configService.getOrThrow<string>(
        'DEVICE_ACCESS_TOKEN_TTL',
      ) as JwtSignOptions['expiresIn'],
    };
    return this.jwtService.sign(payload, options);
  }

  signDeviceRefreshToken(payload: DeviceRefreshTokenPayload): string {
    const options: JwtSignOptions = {
      expiresIn: this.configService.getOrThrow<string>(
        'DEVICE_REFRESH_TOKEN_TTL',
      ) as JwtSignOptions['expiresIn'],
    };
    return this.jwtService.sign(payload, options);
  }

  verifyDeviceToken(token: string): Record<string, unknown> {
    return this.jwtService.verify<Record<string, unknown>>(token);
  }
}
```

---

## Configuration Summary

| Variable | Purpose | Example |
|----------|---------|---------|
| `KEYCLOAK_ISSUER` | Keycloak server URL | `https://keycloak.example.com/realms/smartscreens` |
| `KEYCLOAK_JWKS_URI` | Public key set endpoint | `https://keycloak.example.com/realms/smartscreens/protocol/openid-connect/certs` |
| `JWT_AUDIENCE` | Expected audience in token | `core-service` |
| `DEVICE_JWT_SECRET` | Shared secret for device tokens | 32+ character random string |
| `DEVICE_ACCESS_TOKEN_TTL` | Device access token lifetime | `15m` |
| `DEVICE_REFRESH_TOKEN_TTL` | Device refresh token lifetime | `7d` |

---

## Database Schema

### Parent Table
```sql
CREATE TABLE parent (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  keycloak_id VARCHAR UNIQUE NOT NULL,
  username VARCHAR NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Child Table
```sql
CREATE TABLE child (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  parent_id UUID NOT NULL REFERENCES parent(id) ON DELETE CASCADE,
  name VARCHAR(100) NOT NULL,
  age INT NOT NULL,
  avatar_id VARCHAR(50) NOT NULL,
  status VARCHAR(20) DEFAULT 'pending_link',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(parent_id, name),
  INDEX idx_child_parent_created(parent_id, created_at)
);
```

### Device Table
```sql
CREATE TABLE device (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  child_id UUID NOT NULL REFERENCES child(id) ON DELETE CASCADE,
  parent_id UUID NOT NULL REFERENCES parent(id) ON DELETE CASCADE,
  status VARCHAR(20) DEFAULT 'active',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  revoked_at TIMESTAMPTZ,
  refresh_token_id VARCHAR NOT NULL,
  refresh_token_hash VARCHAR NOT NULL
);
```

---

## Implementation Notes

1. **Token Security**: Refresh tokens use a `tokenId.secret` format where only the hash of the secret is stored in the database—never the secret itself.

2. **Device Lifecycle**: When a new device completes pairing, all previous devices for that child are automatically revoked in a transaction.

3. **Pairing Code Expiry**: Pairing codes are short-lived (typically 10-15 minutes) and can only be used once.

4. **Atomic Operations**: Critical operations (device registration, child activation) use database transactions to ensure consistency.

5. **Parent-Child Relationship**: The relationship is stored in the core service and can be retrieved at any time via the `/parent/me` endpoint.
```

Copy this entire content and save it as a markdown file in your project (e.g., `CORE_SERVICE_API.md`).Copy this entire content and save it as a markdown file in your project (e.g., `CORE_SERVICE_API.md`).