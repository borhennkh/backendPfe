"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
var __metadata = (this && this.__metadata) || function (k, v) {
    if (typeof Reflect === "object" && typeof Reflect.metadata === "function") return Reflect.metadata(k, v);
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.Scene = void 0;
const typeorm_1 = require("typeorm");
const scene_set_entity_1 = require("./scene-set.entity");
const child_reflection_entity_1 = require("../../reflection/entities/child-reflection.entity");
let Scene = class Scene {
    id;
    scene_set_id;
    scene_set;
    scene_order;
    image_filename;
    setting_type;
    narrative_anchor;
    created_at;
    reflections;
};
exports.Scene = Scene;
__decorate([
    (0, typeorm_1.PrimaryGeneratedColumn)('uuid'),
    __metadata("design:type", String)
], Scene.prototype, "id", void 0);
__decorate([
    (0, typeorm_1.Column)('uuid'),
    __metadata("design:type", String)
], Scene.prototype, "scene_set_id", void 0);
__decorate([
    (0, typeorm_1.ManyToOne)(() => scene_set_entity_1.SceneSet, set => set.scenes),
    (0, typeorm_1.JoinColumn)({ name: 'scene_set_id' }),
    __metadata("design:type", scene_set_entity_1.SceneSet)
], Scene.prototype, "scene_set", void 0);
__decorate([
    (0, typeorm_1.Column)('int'),
    __metadata("design:type", Number)
], Scene.prototype, "scene_order", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], Scene.prototype, "image_filename", void 0);
__decorate([
    (0, typeorm_1.Column)(),
    __metadata("design:type", String)
], Scene.prototype, "setting_type", void 0);
__decorate([
    (0, typeorm_1.Column)('text'),
    __metadata("design:type", String)
], Scene.prototype, "narrative_anchor", void 0);
__decorate([
    (0, typeorm_1.CreateDateColumn)(),
    __metadata("design:type", Date)
], Scene.prototype, "created_at", void 0);
__decorate([
    (0, typeorm_1.OneToMany)(() => child_reflection_entity_1.ChildReflection, ref => ref.scene),
    __metadata("design:type", Array)
], Scene.prototype, "reflections", void 0);
exports.Scene = Scene = __decorate([
    (0, typeorm_1.Entity)('scenes')
], Scene);
//# sourceMappingURL=scene.entity.js.map