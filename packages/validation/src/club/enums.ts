export const StatusOptions = ["active", "paused", "archived", "suspended"] as const;
export const PrivacyOptions = ["public", "private", "secret"] as const;
export const ScopeOptions = ["open", "exclusive", "intra"] as const;
/** How people join a club (Club.access). */
export const AccessOptions = ["instant", "application", "invite_only"] as const;


export enum Status {
    Active = "active",
    Paused = "paused",
    Archived = "archived",
    Suspended = "suspended",
}

export enum Privacy {
    Public = "public",
    Private = "private",
    Secret = "secret",
}

export enum Scope {
    OPEN = "open",
    Exclusive = "exclusive",
    INTRA = "intra",
}

export enum Access {
    Instant = "instant",
    Application = "application",
    InviteOnly = "invite_only",
}

/** Starting setup for a new club (Units, unit word, joining defaults, roles). Everything can be changed later. */
export const PresetOptions = ["simple", "university", "organization"] as const;

export enum Preset {
    Simple = "simple",
    University = "university",
    Organization = "organization",
}
