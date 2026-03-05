export type ChildStatusType = 'pending_link' | 'active' | 'disabled';

const VALID_STATUSES: ChildStatusType[] = ['pending_link', 'active', 'disabled'];

export class ChildStatus {
  private constructor(private readonly value: ChildStatusType) {}

  static pending(): ChildStatus {
    return new ChildStatus('pending_link');
  }

  static active(): ChildStatus {
    return new ChildStatus('active');
  }

  static disabled(): ChildStatus {
    return new ChildStatus('disabled');
  }

  static from(raw: string): ChildStatus {
    if (!VALID_STATUSES.includes(raw as ChildStatusType)) {
      throw new Error(
        `Invalid child status "${raw}". Must be one of: ${VALID_STATUSES.join(', ')}`,
      );
    }
    return new ChildStatus(raw as ChildStatusType);
  }

  getValue(): ChildStatusType {
    return this.value;
  }

  equals(other: ChildStatus): boolean {
    return this.value === other.value;
  }
}
