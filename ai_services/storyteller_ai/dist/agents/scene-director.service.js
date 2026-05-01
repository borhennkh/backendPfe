"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __metadata = (this && this.__metadata) || function (k, v) {
    if (typeof Reflect === "object" && typeof Reflect.metadata === "function") return Reflect.metadata(k, v);
};
var SceneDirectorService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.SceneDirectorService = void 0;
const common_1 = require("@nestjs/common");
const ai_service_1 = require("../ai/ai.service");
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const NEGATIVE_PROMPT = 'realistic, photorealistic, dark, scary, violence, blood, adult, ' +
    'horror, uncanny, text, words, ugly, bad anatomy, deformed';
let SceneDirectorService = SceneDirectorService_1 = class SceneDirectorService {
    aiService;
    logger = new common_1.Logger(SceneDirectorService_1.name);
    constructor(aiService) {
        this.aiService = aiService;
    }
    async generateScene(input) {
        this.logger.log(`Generating scene for beat type: ${input.beat_type}`);
        const imagePrompt = await this.buildImagePrompt(input);
        const controlImageB64 = this.loadScribbleTemplate(input.beat_type);
        const scene_image_b64 = await this.aiService.generateImage(imagePrompt, NEGATIVE_PROMPT, controlImageB64);
        return { scene_image_b64, image_prompt: imagePrompt };
    }
    async buildImagePrompt(input) {
        const characterSummary = input.characters
            .map(c => `a ${c.species} named ${c.name}`)
            .join(' and ');
        const system = `You are an art director for a children's picture book. Write a single concise image generation prompt.
Focus on composition, characters, setting, and mood. Keep it under 60 words. No adult content.`;
        const user = `Scene: ${characterSummary} in ${input.setting}.
Story moment: ${input.narrative_text.slice(0, 200)}
Mood: ${input.emotional_tone}
Style: children's book watercolor illustration, soft pastel colors, warm light, cute friendly characters, magical atmosphere`;
        return this.aiService.chat(system, user, false);
    }
    loadScribbleTemplate(beatType) {
        const templatePath = path.join(process.cwd(), 'assets', 'scene_templates', `${beatType}.png`);
        if (!fs.existsSync(templatePath)) {
            this.logger.warn(`Template not found: ${templatePath}, using fallback encounter.png`);
            const fallback = path.join(process.cwd(), 'assets', 'scene_templates', 'encounter.png');
            return fs.readFileSync(fallback).toString('base64');
        }
        return fs.readFileSync(templatePath).toString('base64');
    }
};
exports.SceneDirectorService = SceneDirectorService;
exports.SceneDirectorService = SceneDirectorService = SceneDirectorService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [ai_service_1.AiService])
], SceneDirectorService);
//# sourceMappingURL=scene-director.service.js.map