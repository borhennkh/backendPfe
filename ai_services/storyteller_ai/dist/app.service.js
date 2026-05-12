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
var AppService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.AppService = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("typeorm");
const species_safety_override_entity_1 = require("./safety/entities/species-safety-override.entity");
const place_safety_override_entity_1 = require("./safety/entities/place-safety-override.entity");
const scene_set_entity_1 = require("./scene/entities/scene-set.entity");
const scene_entity_1 = require("./scene/entities/scene.entity");
let AppService = AppService_1 = class AppService {
    em;
    logger = new common_1.Logger(AppService_1.name);
    constructor(em) {
        this.em = em;
    }
    async onModuleInit() {
        this.logger.log('Checking database seed...');
        const speciesCount = await this.em.count(species_safety_override_entity_1.SpeciesSafetyOverride);
        if (speciesCount === 0) {
            this.logger.log('Seeding Night Hag / Jar Wizard species override...');
            await this.em.save(species_safety_override_entity_1.SpeciesSafetyOverride, this.em.create(species_safety_override_entity_1.SpeciesSafetyOverride, {
                species_name: "Night Hag",
                display_name: "The Jar Wizard",
                child_safe_definition: "A mysterious dream visitor who quietly collects bright and imaginative dreams in glowing jars. He is not truly mean, but he becomes stronger when children feel afraid of him. When ignored, he loses his power and fades away, returning the dreams he collected.",
                appearance_traits: [
                    "wears a reddish-brown cloak and scarf",
                    "curled hat with spiral ear covers",
                    "carries many glowing glass jars",
                    "jars filled with colorful swirling dream lights",
                    "slightly hunched posture",
                    "soft glowing aura around him",
                    "detailed leather armor with magical designs"
                ],
                behavior_traits: [
                    "quietly appears in dreams without warning",
                    "collects dreams and stores them in jars",
                    "moves slowly and carefully like a collector",
                    "reacts strongly when ignored",
                    "tries to get attention through strange dream changes",
                    "fades away when no one fears or notices him"
                ],
                forbidden_concepts: [
                    "violence", "blood", "death", "horror", "evil intent",
                    "harm to children", "dark rituals", "souls", "terror"
                ],
                recommended_lesson: "Teach children that fear can give power to things that are not truly dangerous. By staying calm, confident, and continuing their imagination, they can overcome their fears and protect their dreams."
            }));
        }
        const placesCount = await this.em.count(place_safety_override_entity_1.PlaceSafetyOverride);
        if (placesCount === 0) {
            this.logger.log('Seeding Dream Realm place override...');
            await this.em.save(place_safety_override_entity_1.PlaceSafetyOverride, this.em.create(place_safety_override_entity_1.PlaceSafetyOverride, {
                place_name: "The Dream Realm",
                display_name: "The Dream Realm",
                child_safe_definition: "A magical world that exists inside dreams, where imagination comes to life. It is filled with floating islands, glowing clouds, playful creatures, and ever-changing landscapes shaped by thoughts and feelings. The Dream Realm can be bright and joyful when dreams are happy, or strange and confusing when dreams are troubled, but it always responds to the dreamer's emotions and imagination.",
                forbidden_concepts: [
                    "death", "violence", "blood", "horror", "torture",
                    "evil domination", "permanent harm", "dark rituals"
                ]
            }));
        }
        const sceneSetCount = await this.em.count(scene_set_entity_1.SceneSet);
        if (sceneSetCount === 0) {
            this.logger.log('Seeding Jar Wizard SceneSet...');
            const savedSet = await this.em.save(scene_set_entity_1.SceneSet, this.em.create(scene_set_entity_1.SceneSet, {
                set_name: "Jar Wizard",
                theme: "Facing Fear",
                value_tags: ["courage", "self-belief", "imagination"],
                scene_count: 5,
                species_compatibility: {
                    allowed: ["Night Hag"],
                    disallowed: []
                },
                character_count_range: {
                    min: 1,
                    max: 2
                },
                folder_path: "assets/scene_sets/jar_wizard/",
                is_active: true
            }));
            this.logger.log('Seeding Jar Wizard Scenes...');
            await this.em.save(scene_entity_1.Scene, [
                this.em.create(scene_entity_1.Scene, {
                    scene_set: savedSet,
                    scene_order: 1,
                    image_filename: "scene_1.jpg",
                    setting_type: "A glowing dream world with floating islands and soft clouds",
                    narrative_anchor: "A child explores a beautiful dream as a shadowy Jar Wizard quietly appears in the distance."
                }),
                this.em.create(scene_entity_1.Scene, {
                    scene_set: savedSet,
                    scene_order: 2,
                    image_filename: "scene_2.jpg",
                    setting_type: "Inside a vibrant dream filled with magical creatures and light",
                    narrative_anchor: "The Jar Wizard captures a piece of the dream and seals it inside one of his glowing jars."
                }),
                this.em.create(scene_entity_1.Scene, {
                    scene_set: savedSet,
                    scene_order: 3,
                    image_filename: "scene_3.jpg",
                    setting_type: "A distorted nightmare version of the dream world",
                    narrative_anchor: "The dream collapses into a nightmare as the child realizes something is wrong."
                }),
                this.em.create(scene_entity_1.Scene, {
                    scene_set: savedSet,
                    scene_order: 4,
                    image_filename: "scene_4.jpg",
                    setting_type: "A shifting dream space split between light and darkness",
                    narrative_anchor: "The child turns away from the Jar Wizard and continues dreaming, refusing to fear him."
                }),
                this.em.create(scene_entity_1.Scene, {
                    scene_set: savedSet,
                    scene_order: 5,
                    image_filename: "scene_5.jpg",
                    setting_type: "A calm night sky filled with glowing dream fragments",
                    narrative_anchor: "The Jar Wizard fades away as the jars break and stolen dreams return to the sky."
                })
            ]);
        }
    }
    getHello() {
        return 'Hello World!';
    }
};
exports.AppService = AppService;
exports.AppService = AppService = AppService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [typeorm_1.EntityManager])
], AppService);
//# sourceMappingURL=app.service.js.map