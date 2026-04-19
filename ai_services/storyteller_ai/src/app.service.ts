import { Injectable, OnModuleInit, Logger } from '@nestjs/common';
import { EntityManager } from 'typeorm';
import { SpeciesSafetyOverride } from './safety/entities/species-safety-override.entity';
import { PlaceSafetyOverride } from './safety/entities/place-safety-override.entity';
import { SceneSet } from './scene/entities/scene-set.entity';
import { Scene } from './scene/entities/scene.entity';

@Injectable()
export class AppService implements OnModuleInit {
  private readonly logger = new Logger(AppService.name);

  constructor(private readonly em: EntityManager) {}

  async onModuleInit() {
    this.logger.log('Checking database seed...');

    // Seed Species
    const speciesCount = await this.em.count(SpeciesSafetyOverride);
    if (speciesCount === 0) {
      this.logger.log('Seeding Night Hag / Jar Wizard species override...');
      await this.em.save(SpeciesSafetyOverride, this.em.create(SpeciesSafetyOverride, {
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

    // Seed Places
    const placesCount = await this.em.count(PlaceSafetyOverride);
    if (placesCount === 0) {
      this.logger.log('Seeding Dream Realm place override...');
      await this.em.save(PlaceSafetyOverride, this.em.create(PlaceSafetyOverride, {
        place_name: "The Dream Realm",
        display_name: "The Dream Realm",
        child_safe_definition: "A magical world that exists inside dreams, where imagination comes to life. It is filled with floating islands, glowing clouds, playful creatures, and ever-changing landscapes shaped by thoughts and feelings. The Dream Realm can be bright and joyful when dreams are happy, or strange and confusing when dreams are troubled, but it always responds to the dreamer's emotions and imagination.",
        forbidden_concepts: [
          "death", "violence", "blood", "horror", "torture", 
          "evil domination", "permanent harm", "dark rituals"
        ]
      }));
    }

    // Seed Scene Set & Scenes
    const sceneSetCount = await this.em.count(SceneSet);
    if (sceneSetCount === 0) {
      this.logger.log('Seeding Jar Wizard SceneSet...');
      const savedSet = await this.em.save(SceneSet, this.em.create(SceneSet, {
        set_name: "Jar Wizard",
        theme: "Facing Fear", // From user JSON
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
      await this.em.save(Scene, [
        this.em.create(Scene, {
          scene_set: savedSet,
          scene_order: 1,
          image_filename: "scene_1.jpg",
          setting_type: "A glowing dream world with floating islands and soft clouds",
          narrative_anchor: "A child explores a beautiful dream as a shadowy Jar Wizard quietly appears in the distance."
        }),
        this.em.create(Scene, {
          scene_set: savedSet,
          scene_order: 2,
          image_filename: "scene_2.jpg",
          setting_type: "Inside a vibrant dream filled with magical creatures and light",
          narrative_anchor: "The Jar Wizard captures a piece of the dream and seals it inside one of his glowing jars."
        }),
        this.em.create(Scene, {
          scene_set: savedSet,
          scene_order: 3,
          image_filename: "scene_3.jpg",
          setting_type: "A distorted nightmare version of the dream world",
          narrative_anchor: "The dream collapses into a nightmare as the child realizes something is wrong."
        }),
        this.em.create(Scene, {
          scene_set: savedSet,
          scene_order: 4,
          image_filename: "scene_4.jpg",
          setting_type: "A shifting dream space split between light and darkness",
          narrative_anchor: "The child turns away from the Jar Wizard and continues dreaming, refusing to fear him."
        }),
        this.em.create(Scene, {
          scene_set: savedSet,
          scene_order: 5,
          image_filename: "scene_5.jpg",
          setting_type: "A calm night sky filled with glowing dream fragments",
          narrative_anchor: "The Jar Wizard fades away as the jars break and stolen dreams return to the sky."
        })
      ]);
    }
  }

  getHello(): string {
    return 'Hello World!';
  }
}
