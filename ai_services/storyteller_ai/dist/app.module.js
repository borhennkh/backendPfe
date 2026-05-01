"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.AppModule = void 0;
const common_1 = require("@nestjs/common");
const config_1 = require("@nestjs/config");
const typeorm_1 = require("@nestjs/typeorm");
const app_controller_1 = require("./app.controller");
const app_service_1 = require("./app.service");
const scene_module_1 = require("./scene/scene.module");
const safety_module_1 = require("./safety/safety.module");
const config_module_1 = require("./config/config.module");
const reflection_module_1 = require("./reflection/reflection.module");
const story_module_1 = require("./story/story.module");
const ai_module_1 = require("./ai/ai.module");
const session_module_1 = require("./session/session.module");
const world_state_module_1 = require("./world-state/world-state.module");
const agents_module_1 = require("./agents/agents.module");
const orchestrator_module_1 = require("./orchestrator/orchestrator.module");
let AppModule = class AppModule {
};
exports.AppModule = AppModule;
exports.AppModule = AppModule = __decorate([
    (0, common_1.Module)({
        imports: [
            config_1.ConfigModule.forRoot({ isGlobal: true }),
            typeorm_1.TypeOrmModule.forRoot({
                type: 'postgres',
                host: process.env.DB_HOST || 'localhost',
                port: Number(process.env.DB_PORT) || 5434,
                username: process.env.DB_USER || 'admin',
                password: process.env.DB_PASSWORD || 'admin',
                database: process.env.DB_NAME || 'storytellerdb',
                autoLoadEntities: true,
                synchronize: true,
            }),
            scene_module_1.SceneModule,
            safety_module_1.SafetyModule,
            config_module_1.ConfigModule,
            reflection_module_1.ReflectionModule,
            story_module_1.StoryModule,
            ai_module_1.AiModule,
            session_module_1.SessionModule,
            world_state_module_1.WorldStateModule,
            agents_module_1.AgentsModule,
            orchestrator_module_1.OrchestratorModule,
        ],
        controllers: [app_controller_1.AppController],
        providers: [app_service_1.AppService],
    })
], AppModule);
//# sourceMappingURL=app.module.js.map