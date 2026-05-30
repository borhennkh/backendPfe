import { Injectable, OnModuleInit, Logger } from '@nestjs/common';
import { EntityManager } from 'typeorm';
import { SpeciesSafetyOverride } from './safety/entities/species-safety-override.entity';
import { PlaceSafetyOverride } from './safety/entities/place-safety-override.entity';
import { SceneSet } from './scene/entities/scene-set.entity';
import { Scene } from './scene/entities/scene.entity';
import { StoryWorld } from './config-options/entities/story-world.entity';
import { NarrativeTone } from './config-options/entities/narrative-tone.entity';
import { StoryValue } from './config-options/entities/story-value.entity';
import { StoryCharacter } from './config-options/entities/story-character.entity';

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

    // ── Seed Story Worlds ─────────────────────────────────────────────────────
    const worldCount = await this.em.count(StoryWorld);
    if (worldCount === 0) {
      this.logger.log('Seeding story worlds...');
      const worlds = [
        { name: 'Enchanted Forest', icon_emoji: '🌲', description: 'A magical forest where ancient trees whisper secrets and every path leads to wonder.', compatible_character_hints: ['Dragon', 'Fox', 'Owl', 'Fairy', 'Pixie', 'Bear', 'Deer', 'Elf', 'Centaur', 'Sprite', 'Gnome', 'Earth Spirit', 'Seed Keeper'] },
        { name: 'Underwater Kingdom', icon_emoji: '🌊', description: 'A shimmering realm beneath the waves filled with glowing coral and ancient sea palaces.', compatible_character_hints: ['Mermaid', 'Sea Serpent', 'Octopus', 'Whale', 'Water Spirit', 'Selkie', 'Turtle'] },
        { name: 'Sky Islands', icon_emoji: '☁️', description: 'Floating islands high above the clouds, connected by rainbow bridges and wind currents.', compatible_character_hints: ['Pegasus', 'Griffin', 'Wind Spirit', 'Phoenix', 'Cloud Weaver', 'Star Child'] },
        { name: 'Ancient Desert Ruins', icon_emoji: '🏛️', description: 'Sun-scorched ruins of a forgotten civilisation, hiding treasures and old magic.', compatible_character_hints: ['Phoenix', 'Shape-shifter', 'Alchemist', 'Faun', 'Dragon', 'Fire Spirit', 'Map Maker', 'Centaur'] },
        { name: 'Snowy Mountain Peak', icon_emoji: '⛰️', description: 'A majestic snow-covered mountain where brave adventurers find clarity and strength.', compatible_character_hints: ['Dragon', 'Bear', 'Gentle Wolf', 'Earth Spirit', 'Gnome', 'Dwarf', 'Elf', 'Griffin'] },
        { name: 'Magical Night Market', icon_emoji: '🏮', description: 'A lantern-lit market that only appears at night, full of wonders from every corner of the world.', compatible_character_hints: ['Fairy', 'Pixie', 'Fox', 'Cat', 'Crow', 'Bard', 'Wizard', 'Friendly Witch', 'Alchemist', 'Lantern Guide'] },
        { name: 'Crystal Caves', icon_emoji: '💎', description: 'A labyrinth of sparkling crystal tunnels deep underground, glowing with ancient light.', compatible_character_hints: ['Earth Spirit', 'Gnome', 'Dwarf', 'Dragon', 'Firefly', 'Elf', 'Fairy', 'Sprite', 'Alchemist'] },
        { name: 'Dream Realm', icon_emoji: '✨', description: 'A shifting world made of imagination itself, where anything is possible and nothing is permanent.', compatible_character_hints: ['Dream Walker', 'Star Child', 'Moon Keeper', 'Firefly', 'Selkie', 'Cloud Weaver', 'Kirin', 'Light Spirit'] },
        { name: 'Starship', icon_emoji: '🚀', description: 'A gleaming vessel sailing through the stars, crew united by curiosity and courage.', compatible_character_hints: ['Clockwork Knight', 'Shape-shifter', 'Map Maker', 'Phoenix', 'Star Child'] },
        { name: 'Jungle Temple', icon_emoji: '🌺', description: 'A moss-covered temple deep in a vibrant jungle, alive with mystery and ancient wisdom.', compatible_character_hints: ['Owl', 'Bear', 'Octopus', 'Faun', 'Shape-shifter', 'Turtle', 'Butterfly', 'Centaur', 'Fire Spirit', 'Map Maker'] },
        { name: 'Cloud Village', icon_emoji: '🌤️', description: 'A cosy village built on clouds, where the sun always shines and neighbours share everything.', compatible_character_hints: ['Cloud Weaver', 'Pegasus', 'Wind Spirit', 'Fairy', 'Griffin'] },
        { name: 'Pirate Cove', icon_emoji: '⚓', description: 'A hidden cove sheltering a fleet of colourful ships, where every voyage is a new story.', compatible_character_hints: ['Mermaid', 'Sea Serpent', 'Octopus', 'Whale', 'Crow', 'Fox', 'Map Maker', 'Water Spirit', 'Bard'] },
        { name: 'Clockwork Kingdom', icon_emoji: '⚙️', description: 'A marvellous city of gears and gadgets where inventors and thinkers make impossible things real.', compatible_character_hints: ['Clockwork Knight', 'Lantern Guide', 'Map Maker', 'Shape-shifter', 'Alchemist', 'Dwarf'] },
        { name: 'Rainbow Meadows', icon_emoji: '🌈', description: 'Endless colourful meadows where flowers sing and every colour has its own gentle magic.', compatible_character_hints: ['Unicorn', 'Butterfly', 'Fairy', 'Pixie', 'Deer', 'Rabbit', 'Kirin', 'Light Spirit', 'Seed Keeper'] },
        { name: 'Haunted Garden', icon_emoji: '🌿', description: 'A beautiful overgrown garden full of curious mystery — not scary, just full of secrets waiting to be discovered.', compatible_character_hints: ['Owl', 'Crow', 'Firefly', 'Moon Keeper', 'Gnome', 'Dream Walker', 'Cat', 'Earth Spirit', 'Friendly Witch', 'Sprite'] },
      ];
      for (const w of worlds) {
        await this.em.save(StoryWorld, this.em.create(StoryWorld, w));
      }
    }

    // ── Seed Narrative Tones ──────────────────────────────────────────────────
    const toneCount = await this.em.count(NarrativeTone);
    if (toneCount === 0) {
      this.logger.log('Seeding narrative tones...');
      const tones = [
        { name: 'Discovery & Wonder', icon_emoji: '🔭', description: 'A journey of exploration where every discovery sparks amazement.' },
        { name: 'Courage & Bravery', icon_emoji: '🦁', description: 'A story about facing challenges head-on and finding inner strength.' },
        { name: 'Mischief & Playfulness', icon_emoji: '😄', description: 'A lighthearted adventure full of clever tricks and joyful surprises.' },
        { name: 'Facing Fear', icon_emoji: '🌟', description: 'A story about confronting what scares us and discovering it is manageable.' },
        { name: 'Friendship & Teamwork', icon_emoji: '🤝', description: 'A tale where bonds are formed and goals are reached together.' },
        { name: 'Mystery & Puzzle-Solving', icon_emoji: '🔍', description: 'A winding mystery where clues lead to surprising truths.' },
        { name: 'Kindness & Empathy', icon_emoji: '💝', description: 'A warm story where understanding others makes all the difference.' },
        { name: 'Resilience', icon_emoji: '💪', description: 'A story about trying again after setbacks and never giving up.' },
        { name: 'Curiosity', icon_emoji: '🧐', description: 'An adventure driven by asking questions and wanting to understand the world.' },
        { name: 'Grand Adventure', icon_emoji: '⚔️', description: 'An epic journey with high stakes, big decisions, and unforgettable moments.' },
      ];
      for (const t of tones) {
        await this.em.save(NarrativeTone, this.em.create(NarrativeTone, t));
      }
    }

    // ── Seed Story Values ─────────────────────────────────────────────────────
    const valueCount = await this.em.count(StoryValue);
    if (valueCount === 0) {
      this.logger.log('Seeding story values...');
      const values = [
        // Social
        { name: 'Kindness', category: 'social' }, { name: 'Generosity', category: 'social' },
        { name: 'Empathy', category: 'social' }, { name: 'Forgiveness', category: 'social' },
        { name: 'Sharing', category: 'social' }, { name: 'Inclusion', category: 'social' },
        { name: 'Helpfulness', category: 'social' }, { name: 'Gratitude', category: 'social' },
        { name: 'Patience', category: 'social' },
        // Character
        { name: 'Courage', category: 'character' }, { name: 'Honesty', category: 'character' },
        { name: 'Responsibility', category: 'character' }, { name: 'Perseverance', category: 'character' },
        { name: 'Humility', category: 'character' }, { name: 'Integrity', category: 'character' },
        { name: 'Self-control', category: 'character' },
        // Relationship
        { name: 'Friendship', category: 'relationship' }, { name: 'Teamwork', category: 'relationship' },
        { name: 'Trust', category: 'relationship' }, { name: 'Loyalty', category: 'relationship' },
        { name: 'Respect', category: 'relationship' }, { name: 'Listening', category: 'relationship' },
        { name: 'Communication', category: 'relationship' },
        // Growth
        { name: 'Curiosity', category: 'growth' }, { name: 'Creativity', category: 'growth' },
        { name: 'Learning from mistakes', category: 'growth' }, { name: 'Trying new things', category: 'growth' },
        { name: 'Asking for help', category: 'growth' }, { name: 'Problem-solving', category: 'growth' },
        { name: 'Adaptability', category: 'growth' },
      ];
      for (const v of values) {
        await this.em.save(StoryValue, this.em.create(StoryValue, v));
      }
    }

    // ── Seed Story Characters ─────────────────────────────────────────────────
    const characterCount = await this.em.count(StoryCharacter);
    if (characterCount === 0) {
      this.logger.log('Seeding story characters...');
      const characters: Partial<StoryCharacter>[] = [
        // Magical Creatures
        { name: 'Dragon', character_type: 'magical', icon_emoji: '🐉', compatible_worlds: ['Enchanted Forest', 'Sky Islands', 'Ancient Desert Ruins', 'Snowy Mountain Peak', 'Crystal Caves'], safe_description: 'A large, wise, and gentle dragon with shimmering scales. Brave and loyal, always willing to help friends in need.' },
        { name: 'Unicorn', character_type: 'magical', icon_emoji: '🦄', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows', 'Dream Realm'], safe_description: 'A graceful unicorn with a glowing horn that can heal and bring joy. Pure-hearted and full of gentle wisdom.' },
        { name: 'Phoenix', character_type: 'magical', icon_emoji: '🔥', compatible_worlds: ['Sky Islands', 'Ancient Desert Ruins', 'Jungle Temple'], safe_description: 'A radiant bird of golden and red feathers that symbolises rebirth and hope. Warm, brave, and always inspiring.' },
        { name: 'Griffin', character_type: 'magical', icon_emoji: '🦅', compatible_worlds: ['Sky Islands', 'Cloud Village', 'Snowy Mountain Peak'], safe_description: 'A noble creature with the body of a lion and wings of an eagle. Proud, protective, and deeply honourable.' },
        { name: 'Pegasus', character_type: 'magical', icon_emoji: '🐴', compatible_worlds: ['Sky Islands', 'Cloud Village', 'Rainbow Meadows'], safe_description: 'A beautiful winged horse that soars through the sky with grace and joy. Gentle, free-spirited, and full of wonder.' },
        { name: 'Mermaid', character_type: 'magical', icon_emoji: '🧜', compatible_worlds: ['Underwater Kingdom', 'Pirate Cove'], safe_description: 'A friendly sea dweller with a shimmering tail who guards the ocean\'s secrets and loves to sing and explore.' },
        { name: 'Sea Serpent', character_type: 'magical', icon_emoji: '🐍', compatible_worlds: ['Underwater Kingdom', 'Pirate Cove'], safe_description: 'A long, gentle sea creature that glides through deep waters. Wise, calm, and a keeper of ancient ocean stories.' },
        { name: 'Fairy', character_type: 'magical', icon_emoji: '🧚', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows', 'Magical Night Market', 'Crystal Caves'], safe_description: 'A tiny magical being with shimmering wings who loves spreading kindness and solving small problems with creativity.' },
        { name: 'Pixie', character_type: 'magical', icon_emoji: '✨', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows', 'Magical Night Market'], safe_description: 'A mischievous little creature full of energy and laughter. Means well and always brings fun wherever they go.' },
        { name: 'Gnome', character_type: 'magical', icon_emoji: '🍄', compatible_worlds: ['Crystal Caves', 'Enchanted Forest', 'Haunted Garden', 'Snowy Mountain Peak'], safe_description: 'A small, clever gnome who lives underground and knows all the secrets of rocks, roots, and hidden paths.' },
        { name: 'Gentle Giant', character_type: 'magical', icon_emoji: '🏔️', compatible_worlds: ['Snowy Mountain Peak', 'Enchanted Forest', 'Ancient Desert Ruins'], safe_description: 'A very large but incredibly kind giant who is careful with everything tiny and loves helping those smaller than them.' },
        { name: 'Kirin', character_type: 'magical', icon_emoji: '🌟', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows', 'Dream Realm'], safe_description: 'A majestic creature like a gentle dragon-horse that brings good fortune and peace wherever it walks.' },
        { name: 'Selkie', character_type: 'magical', icon_emoji: '🌊', compatible_worlds: ['Underwater Kingdom', 'Pirate Cove', 'Dream Realm'], safe_description: 'A graceful being who can transform between seal and human form. Thoughtful, curious, and deeply connected to the sea.' },
        { name: 'Sprite', character_type: 'magical', icon_emoji: '🌿', compatible_worlds: ['Enchanted Forest', 'Haunted Garden', 'Crystal Caves'], safe_description: 'A tiny forest spirit tied to nature, with the ability to make plants grow and animals calm.' },
        // Talking Animals
        { name: 'Fox', character_type: 'animal', icon_emoji: '🦊', compatible_worlds: ['Enchanted Forest', 'Magical Night Market', 'Pirate Cove', 'Haunted Garden'], safe_description: 'A clever and curious fox who loves solving puzzles and making friends in unexpected places.' },
        { name: 'Owl', character_type: 'animal', icon_emoji: '🦉', compatible_worlds: ['Enchanted Forest', 'Haunted Garden', 'Magical Night Market', 'Jungle Temple'], safe_description: 'A wise old owl who always knows what to say when things get confusing. Patient and thoughtful.' },
        { name: 'Bear', character_type: 'animal', icon_emoji: '🐻', compatible_worlds: ['Enchanted Forest', 'Snowy Mountain Peak', 'Jungle Temple'], safe_description: 'A big-hearted bear who is strong but gentle, and who always makes everyone feel safe and welcome.' },
        { name: 'Rabbit', character_type: 'animal', icon_emoji: '🐰', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows'], safe_description: 'A quick and energetic rabbit who is brave despite being small, and always ready to help.' },
        { name: 'Gentle Wolf', character_type: 'animal', icon_emoji: '🐺', compatible_worlds: ['Enchanted Forest', 'Snowy Mountain Peak'], safe_description: 'A misunderstood wolf who is actually kind, loyal, and protective of those they call family.' },
        { name: 'Cat', character_type: 'animal', icon_emoji: '🐱', compatible_worlds: ['Magical Night Market', 'Haunted Garden'], safe_description: 'A confident and independent cat with a secret soft side, who always knows more than they let on.' },
        { name: 'Crow', character_type: 'animal', icon_emoji: '🐦', compatible_worlds: ['Haunted Garden', 'Pirate Cove', 'Magical Night Market'], safe_description: 'A sharp-minded crow who collects shiny ideas and always finds the cleverest solution to problems.' },
        { name: 'Turtle', character_type: 'animal', icon_emoji: '🐢', compatible_worlds: ['Underwater Kingdom', 'Jungle Temple'], safe_description: 'A calm and unhurried turtle who carries ancient wisdom and always reminds others that slow and steady wins.' },
        { name: 'Deer', character_type: 'animal', icon_emoji: '🦌', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows'], safe_description: 'A gentle and graceful deer who is shy at first but deeply loyal and kind once trust is earned.' },
        { name: 'Hedgehog', character_type: 'animal', icon_emoji: '🦔', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows', 'Crystal Caves'], safe_description: 'A small, cautious hedgehog who rolls up when scared but is brave and warm-hearted underneath.' },
        { name: 'Firefly', character_type: 'animal', icon_emoji: '🌟', compatible_worlds: ['Enchanted Forest', 'Crystal Caves', 'Haunted Garden', 'Dream Realm'], safe_description: 'A tiny glowing firefly who lights up the darkest paths and never lets anyone feel alone.' },
        { name: 'Whale', character_type: 'animal', icon_emoji: '🐳', compatible_worlds: ['Underwater Kingdom', 'Pirate Cove'], safe_description: 'A gentle, ancient whale who hums songs that carry stories across the entire ocean.' },
        { name: 'Octopus', character_type: 'animal', icon_emoji: '🐙', compatible_worlds: ['Underwater Kingdom', 'Pirate Cove', 'Jungle Temple'], safe_description: 'A wonderfully creative octopus who can solve any problem with eight clever ideas at once.' },
        { name: 'Butterfly', character_type: 'animal', icon_emoji: '🦋', compatible_worlds: ['Rainbow Meadows', 'Jungle Temple', 'Enchanted Forest'], safe_description: 'A beautiful butterfly who has learned that change and growth are always worth the journey.' },
        // Fantastical Beings
        { name: 'Elf', character_type: 'fantastical', icon_emoji: '🧝', compatible_worlds: ['Enchanted Forest', 'Crystal Caves', 'Snowy Mountain Peak'], safe_description: 'A nimble elf who is deeply connected to nature and has a talent for crafting and healing.' },
        { name: 'Dwarf', character_type: 'fantastical', icon_emoji: '⚒️', compatible_worlds: ['Crystal Caves', 'Snowy Mountain Peak', 'Clockwork Kingdom'], safe_description: 'A sturdy, hard-working dwarf who builds wonderful things and is fiercely loyal to friends.' },
        { name: 'Centaur', character_type: 'fantastical', icon_emoji: '🏇', compatible_worlds: ['Enchanted Forest', 'Ancient Desert Ruins', 'Jungle Temple'], safe_description: 'A proud centaur who blends the wisdom of a scholar with the speed and strength of a horse.' },
        { name: 'Faun', character_type: 'fantastical', icon_emoji: '🌿', compatible_worlds: ['Enchanted Forest', 'Jungle Temple', 'Ancient Desert Ruins'], safe_description: 'A playful faun who loves music and dancing and whose flute can calm even the most troubled hearts.' },
        { name: 'Shape-shifter', character_type: 'fantastical', icon_emoji: '🌀', compatible_worlds: ['Dream Realm', 'Ancient Desert Ruins', 'Starship', 'Jungle Temple'], safe_description: 'A friendly being who can change their appearance and always uses this gift to help others, never to deceive.' },
        { name: 'Wizard', character_type: 'fantastical', icon_emoji: '🧙', compatible_worlds: ['Enchanted Forest', 'Crystal Caves', 'Magical Night Market', 'Ancient Desert Ruins'], safe_description: 'A thoughtful wizard whose magic comes from years of study and a deep desire to help others.' },
        { name: 'Friendly Witch', character_type: 'fantastical', icon_emoji: '🧹', compatible_worlds: ['Haunted Garden', 'Magical Night Market', 'Crystal Caves'], safe_description: 'A warm-hearted witch whose potions and spells always heal rather than harm, and whose garden grows the rarest herbs.' },
        { name: 'Alchemist', character_type: 'fantastical', icon_emoji: '⚗️', compatible_worlds: ['Clockwork Kingdom', 'Crystal Caves', 'Ancient Desert Ruins', 'Magical Night Market'], safe_description: 'A curious alchemist who mixes ingredients to create marvellous things and is always searching for new discoveries.' },
        { name: 'Bard', character_type: 'fantastical', icon_emoji: '🎶', compatible_worlds: ['Magical Night Market', 'Enchanted Forest', 'Pirate Cove'], safe_description: 'A travelling storyteller and musician whose songs carry the history of every land they have visited.' },
        // Elemental Spirits
        { name: 'Fire Spirit', character_type: 'elemental', icon_emoji: '🔥', compatible_worlds: ['Ancient Desert Ruins', 'Jungle Temple', 'Crystal Caves'], safe_description: 'A warm and energetic fire spirit whose flame gives light and warmth, never harm. Passionate and inspiring.' },
        { name: 'Water Spirit', character_type: 'elemental', icon_emoji: '💧', compatible_worlds: ['Underwater Kingdom', 'Enchanted Forest', 'Pirate Cove'], safe_description: 'A calm and flowing water spirit who brings clarity and peace, and helps things grow.' },
        { name: 'Wind Spirit', character_type: 'elemental', icon_emoji: '🌬️', compatible_worlds: ['Sky Islands', 'Cloud Village', 'Snowy Mountain Peak'], safe_description: 'A free and playful wind spirit who carries messages between worlds and loves to race and explore.' },
        { name: 'Earth Spirit', character_type: 'elemental', icon_emoji: '🌱', compatible_worlds: ['Enchanted Forest', 'Crystal Caves', 'Snowy Mountain Peak', 'Haunted Garden'], safe_description: 'A slow, steady, and immensely patient earth spirit who helps things grow and keeps the ground solid underfoot.' },
        { name: 'Light Spirit', character_type: 'elemental', icon_emoji: '✨', compatible_worlds: ['Rainbow Meadows', 'Dream Realm', 'Crystal Caves'], safe_description: 'A radiant spirit made of pure light who chases away shadows and helps others see clearly.' },
        { name: 'Star Child', character_type: 'elemental', icon_emoji: '⭐', compatible_worlds: ['Starship', 'Dream Realm', 'Sky Islands'], safe_description: 'A small being made of starlight who fell to the world and is eager to learn everything about it.' },
        { name: 'Moon Keeper', character_type: 'elemental', icon_emoji: '🌙', compatible_worlds: ['Dream Realm', 'Haunted Garden', 'Magical Night Market'], safe_description: 'A gentle keeper of the night sky who watches over sleeping dreamers and makes sure their dreams are safe.' },
        // Whimsical
        { name: 'Cloud Weaver', character_type: 'whimsical', icon_emoji: '☁️', compatible_worlds: ['Sky Islands', 'Cloud Village', 'Dream Realm'], safe_description: 'An artist who sculpts clouds into shapes that tell stories for anyone who looks up.' },
        { name: 'Dream Walker', character_type: 'whimsical', icon_emoji: '💭', compatible_worlds: ['Dream Realm', 'Haunted Garden'], safe_description: 'A traveller who moves between dreams, helping those who are lost find their way back to good thoughts.' },
        { name: 'Map Maker', character_type: 'whimsical', icon_emoji: '🗺️', compatible_worlds: ['Pirate Cove', 'Starship', 'Ancient Desert Ruins', 'Jungle Temple'], safe_description: 'An adventurous cartographer who has mapped every known land and is always searching for places still undiscovered.' },
        { name: 'Clockwork Knight', character_type: 'whimsical', icon_emoji: '⚙️', compatible_worlds: ['Clockwork Kingdom', 'Starship'], safe_description: 'A loyal mechanical knight powered by gears and a kind heart, sworn to protect and serve with honour.' },
        { name: 'Lantern Guide', character_type: 'whimsical', icon_emoji: '🏮', compatible_worlds: ['Magical Night Market', 'Crystal Caves', 'Haunted Garden', 'Dream Realm'], safe_description: 'A quiet guide who carries a lantern that never goes out and always leads travellers safely through the dark.' },
        { name: 'Seed Keeper', character_type: 'whimsical', icon_emoji: '🌱', compatible_worlds: ['Enchanted Forest', 'Rainbow Meadows', 'Jungle Temple', 'Haunted Garden'], safe_description: 'A gentle keeper of rare seeds who plants hope wherever they go and watches patiently as it blooms.' },
      ];
      for (const c of characters) {
        await this.em.save(StoryCharacter, this.em.create(StoryCharacter, c));
      }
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
