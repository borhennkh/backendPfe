import * as Joi from 'joi';

export const validationSchema = Joi.object({
  NODE_ENV: Joi.string()
    .valid('development', 'production', 'test')
    .default('development'),
  PORT: Joi.number().integer().min(1).max(65535).required(),

  // Database
  DB_HOST: Joi.string().required(),
  DB_PORT: Joi.number().integer().min(1).max(65535).required(),
  DB_USER: Joi.string().required(),
  DB_PASSWORD: Joi.string().required(),
  DB_NAME: Joi.string().required(),

  // Keycloak / JWT
  KEYCLOAK_ISSUER: Joi.string().uri().required(),
  KEYCLOAK_JWKS_URI: Joi.string().uri().required(),
  JWT_AUDIENCE: Joi.string().required(),

  // Keycloak admin (server-side registration)
  KEYCLOAK_BASE_URL: Joi.string().uri().required(),
  KEYCLOAK_REALM: Joi.string().required(),
  KEYCLOAK_ADMIN: Joi.string().required(),
  KEYCLOAK_ADMIN_PASSWORD: Joi.string().required(),
  KEYCLOAK_PARENT_ROLE: Joi.string().default('PARENT'),

  // CORS — comma-separated list of allowed origins, e.g. "http://localhost:3001,https://app.example.com"
  CORS_ORIGINS: Joi.string().required(),

  // Device JWT — internal HS256 signing for device authentication
  DEVICE_JWT_SECRET: Joi.string().min(32).required(),
  DEVICE_ACCESS_TOKEN_TTL: Joi.string().required(),
  DEVICE_REFRESH_TOKEN_TTL: Joi.string().required(),
});

export interface AppConfig {
  port: number;
  nodeEnv: string;
  db: {
    host: string;
    port: number;
    user: string;
    password: string;
    name: string;
  };
  keycloak: {
    issuer: string;
    jwksUri: string;
    audience: string;
  };
}
