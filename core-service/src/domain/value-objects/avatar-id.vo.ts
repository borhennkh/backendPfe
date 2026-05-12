export const VALID_AVATAR_IDS = [
  'bear',
  'cat',
  'chicken',
  'gorilla',
  'meerkat',
  'panda',
  'rabbit',
] as const;

export type AvatarIdValue = (typeof VALID_AVATAR_IDS)[number];

export class AvatarId {
  private readonly value: AvatarIdValue;

  private constructor(value: AvatarIdValue) {
    this.value = value;
  }

  static create(raw: string): AvatarId {
    if (!VALID_AVATAR_IDS.includes(raw as AvatarIdValue)) {
      throw new Error(
        `Invalid avatarId "${raw}". Must be one of: ${VALID_AVATAR_IDS.join(', ')}`,
      );
    }
    return new AvatarId(raw as AvatarIdValue);
  }

  toString(): string {
    return this.value;
  }

  equals(other: AvatarId): boolean {
    return this.value === other.value;
  }
}
